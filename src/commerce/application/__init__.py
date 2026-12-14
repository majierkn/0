import hmac
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from commerce.core import cfg, cipher
from commerce.domain import quote, require
from commerce.infrastructure import (
    audit,
    carts,
    categories,
    coupons,
    grants,
    ledger,
    orders,
    partners,
    payouts,
    products,
    refunds,
    rewards,
    session,
    stock,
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


def allowed_role(role):
    return (
        str(role) in cfg.allowed_roles.split(",")
        and role != cfg.guild
        and int(role) > 0
    )


async def create(
    actor,
    name,
    price,
    category="Geral",
    *,
    kind="license",
    asset=None,
    role_id=None,
    days=0,
):
    require(kind in ("license", "file", "role"))
    if kind == "file":
        require(
            cfg.files_enabled
            and asset
            and 0 < len(asset.encode()) <= 64000
            and all(c.isprintable() or c in "\n\r\t" for c in asset)
        )
    if kind == "role":
        require(role_id and allowed_role(role_id) and days in (0, 7, 30, 90))
    require(
        actor == cfg.manager and 0 < len(name.strip()) <= 80 and len(category) <= 60
    )
    quote(price, 1)
    async with session.begin() as db:
        await db.execute(put(categories, name=category).on_conflict_do_nothing())
        i = await db.scalar(
            put(
                products,
                name=name,
                price=price,
                category=category,
                kind=kind,
                asset=encrypt(asset) if kind == "file" else None,
                role_id=role_id if kind == "role" else None,
                days=days if kind == "role" else 0,
            ).returning(products.c.id)
        )
        await db.execute(log(actor, "cadastro", i))
        return i


async def load(actor, product, keys):
    require(actor == cfg.manager and 0 < len(keys) <= 500)
    async with session.begin() as db:
        require(
            await db.scalar(
                select(products.c.id).where(
                    row(products, product), products.c.kind == "license"
                )
            )
        )
        for k in keys:
            require(0 < len(k.strip()) <= 512)
            digest = hmac.digest(cfg.key.encode(), k.strip().encode(), "sha256").hex()
            await db.execute(
                put(stock, product=product, digest=digest, secret=encrypt(k.strip()))
            )
        await db.execute(log(actor, "importação", product))


async def buyer_lock(db, buyer):
    await db.execute(
        select(
            func.pg_advisory_xact_lock(func.hashtextextended(f"{cfg.guild}/{buyer}", 1))
        )
    )


async def cart(db, buyer):
    return (
        await db.execute(
            select(carts).where(
                scope(carts), carts.c.buyer == buyer, carts.c.expires > now()
            )
        )
    ).first()


async def edit_cart(buyer, product, qty, version):
    require(0 <= qty <= 50)
    async with session.begin() as db:
        await buyer_lock(db, buyer)
        old = await cart(db, buyer)
        require(
            (old.version if old else None) == version,
            "Carrinho alterado. Atualize a página.",
        )
        items = old.items if old else {}
        if qty:
            p = (
                await db.execute(
                    select(products).where(row(products, product), products.c.active)
                )
            ).first()
            require(p)
            items[p.id] = dict(name=p.name, price=p.price, qty=qty)
        else:
            require(product in items)
            del items[product]
        require(sum(x["qty"] for x in items.values()) <= 50)
        v = str(uuid4())
        values = dict(items=items, version=v, expires=now() + timedelta(minutes=30))
        await db.execute(
            put(carts, buyer=buyer, **values).on_conflict_do_update(
                index_elements=["guild", "buyer"], set_=values
            )
        )
        return v


async def balance(db, buyer, affiliate=False):
    category = rewards.c.kind.like("affiliate%")
    total = await db.scalar(
        select(func.coalesce(func.sum(rewards.c.amount), 0)).where(
            scope(rewards),
            rewards.c.buyer == buyer,
            rewards.c.available <= now(),
            category if affiliate else ~category,
        )
    )

    if affiliate:
        total -= await db.scalar(
            select(func.coalesce(func.sum(payouts.c.amount), 0)).where(
                scope(payouts), payouts.c.buyer == buyer, payouts.c.status != "rejected"
            )
        )
    return total


async def withdrawal(buyer, amount, key):
    require(cfg.affiliate_percent and amount >= 100)
    async with session.begin() as db:
        await buyer_lock(db, buyer)
        old = (await db.execute(select(payouts).where(row(payouts, key)))).first()
        if old:
            require(old.buyer == buyer and old.amount == amount)
            return
        require(await balance(db, buyer, True) >= amount, "Comissão insuficiente")
        await db.execute(
            put(payouts, id=key, buyer=buyer, amount=amount, status="pending")
        )
        await db.execute(log(buyer, "solicitação de saque", key))


async def payout_review(actor, key, proof=None):
    require(actor == cfg.finance)
    async with session.begin() as db:
        item = (
            await db.execute(select(payouts).where(row(payouts, key)).with_for_update())
        ).first()
        require(item and item.buyer != actor and item.status == "pending")
        if proof:
            await buyer_lock(db, item.buyer)
            require(
                0 < len(proof.strip()) <= 120
                and await balance(db, item.buyer, True) >= 0
            )
        status = "reconciled" if proof else "rejected"
        await db.execute(
            update(payouts)
            .where(row(payouts, key))
            .values(status=status, proof=encrypt(proof) if proof else None)
        )
        await db.execute(log(actor, "saque:" + status, key))


async def enroll(buyer):
    require(0 < cfg.affiliate_percent <= 100)
    async with session.begin() as db:
        await db.execute(
            put(partners, buyer=buyer, code=uuid4().hex[:16]).on_conflict_do_nothing()
        )
        return await db.scalar(
            select(partners.c.code).where(scope(partners), partners.c.buyer == buyer)
        )


async def reserve(buyer, product, qty, price, code, key, *, credit=0, referral=None):
    key = str(UUID(key))
    async with session.begin() as db:
        await buyer_lock(db, buyer)
        old = (await db.execute(select(orders).where(row(orders, key)))).first()
        if old:
            require(
                (old.buyer, old.coupon, old.credit, old.referral)
                == (buyer, code, credit, referral)
            )
            if product:
                require(
                    (old.product, old.qty, old.price) == (product, qty, price)
                    and len(old.lines or {}) <= 1
                )
            return old
        if product:
            items = {str(UUID(product)): dict(price=price, qty=qty)}
        else:
            basket = await cart(db, buyer)
            require(
                basket and basket.version == key and basket.items,
                "Carrinho desatualizado",
            )
            items = basket.items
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
        if referral:
            partner = await db.scalar(
                select(partners.c.buyer).where(
                    scope(partners), partners.c.code == referral
                )
            )
            require(
                0 < cfg.affiliate_percent <= 100 and partner and partner != buyer,
                "Indicação inválida",
            )
        ids = []
        gross = 0
        for pid in sorted(items):
            item = items[pid]
            p = (
                await db.execute(
                    select(products)
                    .where(row(products, pid), products.c.active)
                    .with_for_update()
                )
            ).first()
            require(p and p.price == item["price"], "Revise os preços")
            item["name"] = p.name
            gross += quote(p.price, item["qty"])[0]
            item["kind"] = p.kind
            if p.kind != "license":
                require(item["qty"] == 1)
                if p.kind == "role":
                    require(allowed_role(p.role_id))
                    item.update(role=str(p.role_id), days=p.days)
                else:
                    require(cfg.files_enabled)
                continue
            units = (
                await db.scalars(
                    select(stock.c.id)
                    .where(
                        scope(stock), stock.c.product == pid, stock.c.purchase.is_(None)
                    )
                    .order_by(stock.c.id)
                    .limit(item["qty"])
                    .with_for_update()
                )
            ).all()
            require(len(units) == item["qty"], "Estoque insuficiente")
            ids.extend(units)
        percent = 0
        if code:
            percent = await db.scalar(
                update(coupons)
                .where(scope(coupons), coupons.c.code == code, coupons.c.remaining > 0)
                .values(remaining=coupons.c.remaining - 1)
                .returning(coupons.c.percent)
            )
            require(percent, "Cupom indisponível")
        require(
            credit >= 0 and (not credit or credit <= await balance(db, buyer)),
            "Saldo insuficiente",
        )
        amount = gross - (gross * percent + 50) // 100 - credit
        require(amount > 0, "Mantenha ao menos um centavo para o pagamento externo")
        first = min(items)
        order = (
            await db.execute(
                put(
                    orders,
                    id=key,
                    buyer=buyer,
                    product=first,
                    price=items[first]["price"],
                    qty=sum(x["qty"] for x in items.values()),
                    amount=amount,
                    coupon=code,
                    lines=items,
                    credit=credit,
                    referral=referral,
                    state="reserved",
                    expires=now() + timedelta(minutes=30),
                ).returning(orders)
            )
        ).one()
        await db.execute(
            update(stock).where(scope(stock), stock.c.id.in_(ids)).values(purchase=key)
        )
        if credit:
            await db.execute(
                put(
                    rewards,
                    buyer=buyer,
                    purchase=key,
                    kind="use",
                    amount=-credit,
                    available=now(),
                )
            )
        if not product:
            await db.execute(delete(carts).where(scope(carts), carts.c.buyer == buyer))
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
    if o.credit:
        await db.execute(
            put(
                rewards,
                buyer=o.buyer,
                purchase=o.id,
                kind="release",
                amount=o.credit,
                available=now(),
            )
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
    if state == "available":
        for pid, item in (o.lines or {}).items():
            if item.get("kind") == "role":
                await db.execute(
                    put(
                        grants,
                        purchase=o.id,
                        product=pid,
                        buyer=o.buyer,
                        role_id=int(item["role"]),
                        status="pending",
                        expires=(
                            now() + timedelta(days=item["days"])
                            if item["days"]
                            else None
                        ),
                    )
                )
        for kind, percent in [
            ("cashback", cfg.cashback_percent),
            ("affiliate", cfg.affiliate_percent),
        ]:
            if not 0 < percent <= 100:
                continue
            beneficiary = (
                o.buyer
                if kind == "cashback"
                else await db.scalar(
                    select(partners.c.buyer).where(
                        scope(partners), partners.c.code == o.referral
                    )
                )
            )
            value = o.amount * percent // 100
            if beneficiary and value:
                await db.execute(
                    put(
                        rewards,
                        buyer=beneficiary,
                        purchase=o.id,
                        kind=kind,
                        amount=value,
                        available=now() + timedelta(days=7),
                    )
                )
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
        expected = (
            sum(
                x["qty"]
                for x in o.lines.values()
                if x.get("kind", "license") == "license"
            )
            if o.lines
            else o.qty
        )
        require(keys and len(keys) == expected)
        result = [decrypt(k) for k in keys]
        await change(db, o, "delivered", actor)
        return result


async def refund(actor, key, reason=None, amount=None, reject=False, request_id=None):
    async with session.begin() as db:
        o = await locked(db, key)
        if reason:
            require(
                actor == o.buyer
                and o.state in ("available", "delivered")
                and reason.strip()
                and len(reason) <= 500
            )
            done = await refunded(db, key)
            value = o.amount - done if amount is None else amount
            require(0 < value <= o.amount - done, "Valor excede o disponível")
            await db.execute(
                put(
                    refunds,
                    purchase=key,
                    amount=value,
                    status="requested",
                    previous=o.state,
                    reason=encrypt(reason),
                )
            )
            await change(db, o, "requested", actor)
        else:
            require(
                actor == cfg.finance and actor != o.buyer and o.state == "requested"
            )
            r = (
                await db.execute(
                    select(refunds).where(
                        scope(refunds),
                        refunds.c.purchase == key,
                        refunds.c.status == "requested",
                    )
                )
            ).one()
            require(
                request_id is None or r.id == request_id, "Solicitação desatualizada"
            )
            await db.execute(
                update(refunds)
                .where(row(refunds, r.id))
                .values(status="rejected" if reject else "approved")
            )
            await change(
                db,
                o,
                r.previous if reject else "approved",
                actor,
                next_run=now(),
                attempts=0,
            )


async def refunded(db, key):
    return await db.scalar(
        select(func.coalesce(func.sum(refunds.c.amount), 0)).where(
            scope(refunds), refunds.c.purchase == key, refunds.c.status == "confirmed"
        )
    )


async def confirm_refund(db, o, r, remote):
    require(o.state == "approved" and r.purchase == o.id and remote)
    before = await refunded(db, o.id)
    total = before + r.amount
    require(total <= o.amount)
    await db.execute(
        update(refunds)
        .where(row(refunds, r.id))
        .values(status="confirmed", remote=remote)
    )
    await db.execute(
        put(ledger, purchase=o.id, effect="refund:" + r.id, amount=-r.amount)
    )
    for entry in (
        await db.execute(
            select(rewards).where(
                scope(rewards),
                rewards.c.purchase == o.id,
                rewards.c.kind.in_(["cashback", "affiliate", "use"]),
            )
        )
    ).all():
        delta = (abs(entry.amount) * total // o.amount) - (
            abs(entry.amount) * before // o.amount
        )
        if delta:
            await db.execute(
                put(
                    rewards,
                    buyer=entry.buyer,
                    purchase=o.id,
                    kind=entry.kind + ":reverse:" + r.id,
                    amount=delta if entry.amount < 0 else -delta,
                    available=entry.available,
                )
            )
    await change(db, o, "refunded" if total == o.amount else r.previous, attempts=0)


async def download(actor, key, product):
    require(cfg.files_enabled)
    async with session.begin() as db:
        o = await locked(db, key)
        require(
            o.buyer == actor
            and o.state in ("available", "delivered")
            and (o.lines or {}).get(product, {}).get("kind") == "file"
        )
        asset = await db.scalar(
            select(products.c.asset).where(
                row(products, product), products.c.kind == "file"
            )
        )
        require(asset)
        await db.execute(log(actor, "download", key))
        return decrypt(asset)
