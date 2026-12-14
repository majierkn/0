import hmac
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert

from commerce.core import cfg, cipher
from commerce.domain import quote, require
from commerce.infrastructure import (
    audit,
    categories,
    coupons,
    ledger,
    orders,
    products,
    session,
    stock,
    tickets,
)


def now():
    return datetime.now(timezone.utc)


def scope(t):
    return t.c.guild == cfg.guild


def row(t, i):
    return scope(t) & (t.c.id == i)


def put(t, **kw):
    return insert(t).values(guild=cfg.guild, **kw)


def log(actor, action, target):
    return put(audit, actor=actor, action=action, target=target)


def encrypt(value):
    return cipher.encrypt(value.encode()).decode()


def decrypt(value):
    return cipher.decrypt(value.encode()).decode()


async def category_create(actor, name):
    require(actor == cfg.manager and 0 < len(name.strip()) <= 60)
    async with session.begin() as db:
        i = await db.scalar(
            put(categories, name=name.strip()).returning(categories.c.id)
        )
        await db.execute(log(actor, "categoria", i))


async def create(actor, name, price, category="Geral"):
    require(
        actor == cfg.manager and 0 < len(name.strip()) <= 80 and len(category) <= 60
    )
    quote(price, 1)
    async with session.begin() as db:
        await db.execute(put(categories, name=category).on_conflict_do_nothing())
        i = await db.scalar(
            put(products, name=name, price=price, category=category).returning(
                products.c.id
            )
        )
        await db.execute(log(actor, "cadastro", i))
        return i


async def load(actor, product, keys):
    require(actor == cfg.manager and 0 < len(keys) <= 500)
    async with session.begin() as db:
        require(await db.scalar(select(products.c.id).where(row(products, product))))
        for k in keys:
            require(0 < len(k.strip()) <= 512)
            digest = hmac.digest(cfg.key.encode(), k.strip().encode(), "sha256").hex()
            await db.execute(
                put(stock, product=product, digest=digest, secret=encrypt(k.strip()))
            )
        await db.execute(log(actor, "importação", product))


async def reserve(buyer, product, qty, price, code, key):
    key = str(UUID(key))
    product = str(UUID(product))
    async with session.begin() as db:
        await db.execute(
            select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0)))
        )
        old = (await db.execute(select(orders).where(row(orders, key)))).first()
        if old:
            require(
                (old.buyer, old.product, old.qty, old.price, old.coupon)
                == (buyer, product, qty, price, code)
            )
            return old
        await db.execute(
            select(
                func.pg_advisory_xact_lock(
                    func.hashtextextended(f"{cfg.guild}/{buyer}", 1)
                )
            )
        )
        pending = await db.scalar(
            select(func.count())
            .select_from(orders)
            .where(
                scope(orders),
                orders.c.buyer == buyer,
                orders.c.state.in_(["reserved", "creating", "pending"]),
            )
        )
        require(pending < 3, "Conclua ou cancele suas reservas abertas")
        current = await db.scalar(
            select(products.c.price)
            .where(row(products, product), products.c.active)
            .with_for_update()
        )
        require(price == current, "Revise o preço")
        percent = 0
        if code:
            percent = await db.scalar(
                update(coupons)
                .where(scope(coupons), coupons.c.code == code, coupons.c.remaining > 0)
                .values(remaining=coupons.c.remaining - 1)
                .returning(coupons.c.percent)
            )
            require(percent, "Cupom indisponível")
        amount, _ = quote(price, qty, percent)
        require(amount > 0)
        ids = (
            await db.scalars(
                select(stock.c.id)
                .where(
                    scope(stock), stock.c.product == product, stock.c.purchase.is_(None)
                )
                .order_by(stock.c.id)
                .limit(qty)
                .with_for_update()
            )
        ).all()
        require(len(ids) == qty, "Estoque insuficiente")
        order = (
            await db.execute(
                put(
                    orders,
                    id=key,
                    buyer=buyer,
                    product=product,
                    qty=qty,
                    price=price,
                    amount=amount,
                    coupon=code,
                    state="reserved",
                    expires=now() + timedelta(minutes=30),
                ).returning(orders)
            )
        ).one()
        await db.execute(
            update(stock).where(scope(stock), stock.c.id.in_(ids)).values(purchase=key)
        )
        await db.execute(log(buyer, "reserva", key))
        return order


async def locked(db, key):
    o = (
        await db.execute(select(orders).where(row(orders, key)).with_for_update())
    ).first()
    require(o)
    return o


async def change(db, o, state, actor=None, **values):
    await db.execute(
        update(orders).where(row(orders, o.id)).values(state=state, **values)
    )
    await db.execute(log(actor, state, o.id))


async def expire(db, o, actor=None):
    require(o.state in ("reserved", "creating", "pending"))
    if actor is not None:
        require(o.buyer == actor and o.state == "reserved")
    else:
        require(o.expires <= now())
    await db.execute(
        update(stock)
        .where(scope(stock), stock.c.purchase == o.id)
        .values(purchase=None)
    )
    if o.coupon:
        await db.execute(
            update(coupons)
            .where(scope(coupons), coupons.c.code == o.coupon)
            .values(remaining=coupons.c.remaining + 1)
        )
    await change(db, o, "cancelled" if actor else "expired", actor, qr=None)


async def settle(db, o, remote):
    require(o.remote == remote and remote)
    if o.state not in ("pending", "expired"):
        return
    if o.state == "pending" and o.expires <= now():
        await expire(db, o)
        state = "review"
    else:
        state = "available" if o.state == "pending" else "review"
    await db.execute(put(ledger, purchase=o.id, effect="payment", amount=o.amount))
    await change(db, o, state, email=None, qr=None)


async def redeem(actor, key):
    async with session.begin() as db:
        o = await locked(db, key)
        require(o.buyer == actor and o.state in ("available", "delivered"))
        keys = (
            await db.scalars(
                select(stock.c.secret)
                .where(scope(stock), stock.c.purchase == key)
                .order_by(stock.c.id)
            )
        ).all()
        require(len(keys) == o.qty)
        result = [decrypt(k) for k in keys]
        await change(db, o, "delivered", actor)
        return result


async def refund(actor, key, reason=None):
    async with session.begin() as db:
        o = await locked(db, key)
        if reason:
            require(
                actor == o.buyer
                and o.state in ("available", "delivered")
                and len(reason) <= 500
            )
            await db.execute(
                put(tickets, buyer=actor, purchase=key, reason=encrypt(reason))
            )
            await change(db, o, "requested", actor)
        else:
            require(
                actor == cfg.finance and actor != o.buyer and o.state == "requested"
            )
            await change(db, o, "approved", actor, next_run=now())
