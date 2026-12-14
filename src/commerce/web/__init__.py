import hmac
import secrets
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader
from pydantic import EmailStr
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from commerce.application import (
    balance,
    cart,
    change,
    create,
    decrypt,
    download,
    edit_cart,
    encrypt,
    enroll,
    expire,
    load,
    locked,
    log,
    now,
    payout_review,
    put,
    redeem,
    refund,
    reserve,
    row,
    scope,
    withdrawal,
)
from commerce.core import cfg
from commerce.domain import Conflict, brl, require
from commerce.infrastructure import (
    carts,
    coupons,
    grants,
    inbox,
    ledger,
    orders,
    partners,
    payouts,
    privacy,
    products,
    refunds,
    session,
    sessions,
    stock,
    tickets,
)
from commerce.providers import alternative, signed

app = FastAPI(openapi_url=None)
templates = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=True)
discord = "https://discord.com/api"
cookie = "__Host-commerce"


@app.middleware("http")
async def guard(req: Request, next_handler):
    if req.method == "POST" and (
        not req.headers.get("content-length", "").isdigit()
        or int(req.headers["content-length"]) > 300000
    ):
        return PlainTextResponse("Limite excedido", 413)
    res = await next_handler(req)
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "same-origin",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
        }
    )
    return res


@app.exception_handler(Conflict)
@app.exception_handler(IntegrityError)
async def conflict(req, exc):
    return PlainTextResponse(
        str(exc) if isinstance(exc, Conflict) else "Dados duplicados ou inválidos", 409
    )


@app.exception_handler(422)
async def invalid(req, exc):
    return PlainTextResponse("Verifique os campos", 422)


@app.get("/health")
async def live():
    return {"ok": True}


@app.get("/ready")
async def health():
    from sqlalchemy import text

    async with session.begin() as db:
        if (
            await db.scalar(text("select version_num from alembic_version"))
            != "022payouts"
        ):
            raise HTTPException(503)
    async with session.begin() as db:
        await db.execute(select(products.c.id).limit(1))
    return {"ok": True}


@app.get("/style.css")
async def css():
    return PlainTextResponse(
        Path(__file__).with_name("style.css").read_text(), media_type="text/css"
    )


def redirect(url, sid):
    response = RedirectResponse(url, 303)
    response.set_cookie(
        cookie, sid, secure=True, httponly=True, samesite="lax", max_age=3600
    )
    return response


@app.get("/login")
async def login():
    require(
        cfg.client_id and cfg.client_secret and cfg.origin.startswith("https://"),
        "Configure OAuth Discord",
    )
    state = str(uuid4())
    async with session.begin() as db:
        await db.execute(put(sessions, id=state, expires=now() + timedelta(minutes=5)))
    return redirect(
        discord
        + "/oauth2/authorize?"
        + urlencode(
            dict(
                client_id=cfg.client_id,
                response_type="code",
                scope="identify",
                redirect_uri=cfg.origin + "/callback",
                state=state,
            )
        ),
        state,
    )


@app.get("/callback")
async def callback(req: Request, state: UUID, code: str, iss: str):
    require(iss == "https://discord.com" and str(state) == req.cookies.get(cookie))
    async with session.begin() as db:
        require(
            await db.scalar(
                delete(sessions)
                .where(
                    row(sessions, str(state)),
                    sessions.c.actor.is_(None),
                    sessions.c.expires > now(),
                )
                .returning(sessions.c.id)
            )
        )
    async with httpx.AsyncClient() as client:
        token = await client.post(
            discord + "/oauth2/token",
            data=dict(
                client_id=cfg.client_id,
                client_secret=cfg.client_secret,
                grant_type="authorization_code",
                code=code,
                redirect_uri=cfg.origin + "/callback",
            ),
        )
        require(token.is_success)
        auth = {"Authorization": "Bearer " + token.json()["access_token"]}
        user = await client.get(discord + "/v10/users/@me", headers=auth)
        require(user.is_success)
        actor = int(user.json()["id"])
        member = await client.get(
            f"{discord}/v10/guilds/{cfg.guild}/members/{actor}",
            headers={"Authorization": "Bot " + cfg.bot_token},
        )
        require(member.is_success and not member.json().get("pending"))
    sid = str(uuid4())
    async with session.begin() as db:
        await db.execute(
            put(sessions, id=sid, actor=actor, expires=now() + timedelta(hours=1))
        )
    return redirect("/", sid)


def csrf(sid):
    return hmac.digest(cfg.key.encode(), sid.encode(), "sha256").hex()


async def identity(req, token=None):
    sid = req.cookies.get(cookie, "")
    try:
        UUID(sid)
    except ValueError:
        raise HTTPException(401)
    if token is not None:
        require(
            req.headers.get("origin") == cfg.origin
            and secrets.compare_digest(token.encode(), csrf(sid).encode())
        )
    async with session.begin() as db:
        actor = await db.scalar(
            select(sessions.c.actor).where(
                row(sessions, sid), sessions.c.expires > now()
            )
        )
        if not actor:
            raise HTTPException(401)
        return actor


def render(**kw):
    return HTMLResponse(templates.get_template("index.html").render(brl=brl, **kw))


@app.get("/")
async def home(req: Request, busca: str = ""):
    if not req.cookies.get(cookie):
        return render()
    try:
        actor = await identity(req)
    except (Conflict, HTTPException):
        return render()
    admin = actor == cfg.manager
    finance = actor == cfg.finance
    async with session.begin() as db:
        count = (
            select(func.count())
            .select_from(stock)
            .where(
                scope(stock),
                stock.c.product == products.c.id,
                stock.c.purchase.is_(None),
            )
            .scalar_subquery()
        )
        catalog = (
            await db.execute(
                select(products, count.label("remaining"))
                .where(
                    scope(products),
                    products.c.active,
                    products.c.name.icontains(busca[:80], autoescape=True),
                )
                .order_by(products.c.created.desc())
                .limit(100)
            )
        ).all()
        history = (
            await db.execute(
                select(orders)
                .where(scope(orders), orders.c.buyer == actor)
                .order_by(orders.c.created.desc())
                .limit(100)
            )
        ).all()
        privacy_requests = (
            (
                await db.execute(
                    select(privacy)
                    .where(scope(privacy), privacy.c.status == "open")
                    .order_by(privacy.c.created)
                    .limit(100)
                )
            ).all()
            if admin
            else []
        )
        payout_list = (
            await db.execute(
                select(payouts)
                .where(scope(payouts), True if finance else payouts.c.buyer == actor)
                .order_by(payouts.c.created.desc())
                .limit(100)
            )
        ).all()
        plans = (
            await db.execute(
                select(grants)
                .where(scope(grants), grants.c.buyer == actor)
                .order_by(grants.c.created.desc())
                .limit(100)
            )
        ).all()
        basket = await cart(db, actor)
        credit = await balance(db, actor)
        commission = await balance(db, actor, True)
        partner = await db.scalar(
            select(partners.c.code).where(scope(partners), partners.c.buyer == actor)
        )
        requests = (
            (
                await db.execute(
                    select(refunds).where(
                        scope(refunds), refunds.c.status == "requested"
                    )
                )
            ).all()
            if finance
            else []
        )
        total = (
            await db.scalar(select(func.sum(ledger.c.amount)).where(scope(ledger)))
            if admin or finance
            else None
        )
        cases = (
            await db.execute(
                select(tickets)
                .where(scope(tickets), True if admin else tickets.c.buyer == actor)
                .limit(100)
            )
        ).all()
    return render(
        actor=actor,
        admin=admin,
        finance=finance,
        files=cfg.files_enabled,
        catalog=catalog,
        privacy_requests=privacy_requests,
        plans=plans,
        payout_list=payout_list,
        basket=basket,
        credit=credit,
        commission=commission,
        partner=partner,
        affiliate=cfg.affiliate_percent,
        automatic=cfg.refund_enabled,
        enabled=alternative.enabled,
        history=history,
        requests=requests,
        total=total or 0,
        csrf=csrf(req.cookies[cookie]),
        uid=uuid4,
        decrypt=decrypt,
        cases=cases,
    )


@app.post("/action")
async def action(
    req: Request,
    csrf_token: str = Form(),
    op: str = Form(),
    target: UUID | None = Form(None),
    key: UUID | None = Form(None),
    name: str = Form(""),
    price: int = Form(0),
    qty: int = Form(1),
    code: str = Form(""),
    email: EmailStr | None = Form(None),
    body: str = Form(""),
    kind: str = Form("license"),
    asset: str = Form(""),
    product: UUID | None = Form(None),
    accepted: bool = Form(False),
    credit: int = Form(0),
    referral: str = Form(""),
    value: int | None = Form(None),
):
    actor = await identity(req, csrf_token)
    i = str(target)
    if op == "logout":
        async with session.begin() as db:
            await db.execute(delete(sessions).where(row(sessions, req.cookies[cookie])))
        res = RedirectResponse("/", 303)
        res.delete_cookie(cookie, secure=True)
        return res
    if op == "withdraw":
        require(key and value and accepted)
        await withdrawal(actor, value, str(key))
        return RedirectResponse("/#perfil", 303)
    if op in ("reconcile", "deny"):
        require(target and accepted and (op == "deny" or body.strip()))
        await payout_review(actor, i, body if op == "reconcile" else None)
        return RedirectResponse("/#perfil", 303)
    if op == "enroll":
        await enroll(actor)
        return RedirectResponse("/#perfil", 303)
    if op == "privacy":
        require(body in ("exclusão", "correção", "desvinculação"))
        async with session.begin() as db:
            await db.execute(put(privacy, buyer=actor, kind=body))
            await db.execute(delete(carts).where(scope(carts), carts.c.buyer == actor))
            await db.execute(
                delete(sessions).where(scope(sessions), sessions.c.actor == actor)
            )
        return PlainTextResponse(
            "Solicitação registrada para análise. Carrinho removido e sessões revogadas."
        )
    if op == "basket":
        require(key and accepted)
        await reserve(
            actor,
            None,
            None,
            None,
            code.strip() or None,
            str(key),
            credit=credit,
            referral=referral.strip() or None,
        )
        return RedirectResponse("/#compras", 303)
    if op not in ("create", "coupon"):
        require(target)
    if op == "create":
        require(kind != "role")
        await create(actor, name, price, body, kind=kind, asset=asset)
    elif op == "download":
        content = await download(actor, i, str(product))
        return PlainTextResponse(
            content, headers={"Content-Disposition": "attachment; filename=compra.txt"}
        )
    elif op == "cart":
        await edit_cart(actor, i, qty, str(key) if key else None)
        return RedirectResponse("/#carrinho", 303)
    elif op == "stock":
        await load(actor, i, body.splitlines())
    elif op == "reserve":
        require(key and target and accepted)
        await reserve(actor, i, qty, price, code.strip() or None, str(key))
    elif op == "redeem":
        return PlainTextResponse("\n".join(await redeem(actor, i)))
    elif op == "refund":
        require(body.strip())
        await refund(actor, i, body, value)
    elif op in ("approve", "reject"):
        require(accepted)
        require(key)
        await refund(actor, i, reject=op == "reject", request_id=str(key))
    elif op == "coupon":
        require(
            actor == cfg.manager
            and 0 < len(code.strip()) <= 30
            and 0 < price < 100
            and 0 < qty <= 100000
        )
        async with session.begin() as db:
            cid = await db.scalar(
                put(coupons, code=code.strip(), percent=price, remaining=qty).returning(
                    coupons.c.id
                )
            )
            await db.execute(log(actor, "cupom", cid))
    elif op == "answer":
        require(actor == cfg.manager and 0 < len(body) <= 500)
        async with session.begin() as db:
            require(
                await db.scalar(
                    update(tickets)
                    .where(row(tickets, i), tickets.c.answer.is_(None))
                    .values(answer=encrypt(body))
                    .returning(tickets.c.id)
                )
            )
            await db.execute(log(actor, "resposta", i))
    else:
        async with session.begin() as db:
            o = await locked(db, i)
            require(o.buyer == actor)
            if op == "cancel":
                await expire(db, o, actor)
            elif op == "support":
                require(0 < len(body) <= 500)
                await db.execute(
                    put(tickets, buyer=actor, purchase=i, reason=encrypt(body))
                )
            elif op in ("stripe", "paypal"):
                require(
                    accepted
                    and o.state == "reserved"
                    and o.expires > now()
                    and alternative.enabled(op)
                )
                await change(db, o, "creating", actor, gateway=op, next_run=now())
            elif op == "pix":
                require(
                    email
                    and accepted
                    and cfg.mp_token.startswith("TEST-")
                    and cfg.seller
                    and o.state == "reserved"
                    and o.expires > now(),
                    "Confira a reserva e o ambiente de teste",
                )
                await change(
                    db, o, "creating", actor, email=encrypt(email), next_run=now()
                )
            else:
                raise Conflict()
    return RedirectResponse("/", 303)


@app.post("/webhooks/mercadopago/{account}")
async def webhook(req: Request, account: str):
    resource = req.query_params.get("data.id", "")
    rid = req.headers.get("x-request-id", "")
    if account != cfg.account or not signed(
        resource, rid, req.headers.get("x-signature", ""), cfg.mp_secret
    ):
        raise HTTPException(403)
    try:
        body = await req.json()
        require(body["type"] == "order" and body["data"]["id"] == resource)
    except (KeyError, ValueError, TypeError):
        raise HTTPException(400)
    async with session.begin() as db:
        new = await db.scalar(
            put(inbox, remote=resource, request=rid)
            .on_conflict_do_nothing()
            .returning(inbox.c.id)
        )
        if new:
            await db.execute(
                update(orders)
                .where(
                    scope(orders),
                    orders.c.remote == resource,
                    orders.c.state.in_(["pending", "expired"]),
                    orders.c.next_run > now(),
                )
                .values(next_run=now())
            )
    return {"ok": True}


@app.get("/closing.csv")
async def closing(req: Request):
    from zoneinfo import ZoneInfo

    actor = await identity(req)
    require(actor in (cfg.manager, cfg.finance))
    zone = ZoneInfo("America/Sao_Paulo")
    async with session.begin() as db:
        data = (
            await db.execute(
                select(ledger).where(scope(ledger)).order_by(ledger.c.created)
            )
        ).all()
        await db.execute(log(actor, "exportação financeira", None))
    rows = ["data_sp;pedido;moeda;centavos"]
    for entry in data:
        rows.append(
            f"{entry.created.astimezone(zone).isoformat()};{entry.purchase};BRL;{entry.amount}"
        )
    return PlainTextResponse(
        "\r\n".join(rows),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=fechamento.csv"},
    )


@app.get("/me.json")
async def personal(req: Request):
    actor = await identity(req)
    async with session.begin() as db:
        history = (
            (
                await db.execute(
                    select(
                        orders.c.id,
                        orders.c.created,
                        orders.c.amount,
                        orders.c.credit,
                        orders.c.lines,
                        orders.c.state,
                    ).where(scope(orders), orders.c.buyer == actor)
                )
            )
            .mappings()
            .all()
        )
        cases = (
            await db.execute(
                select(tickets).where(scope(tickets), tickets.c.buyer == actor)
            )
        ).all()
        await db.execute(log(actor, "exportação pessoal", None))
        return {
            "discord": str(actor),
            "servidor": str(cfg.guild),
            "pedidos": [dict(x) for x in history],
            "credito": await balance(db, actor),
            "chamados": [
                {
                    "id": t.id,
                    "motivo": decrypt(t.reason),
                    "resposta": decrypt(t.answer) if t.answer else None,
                }
                for t in cases
            ],
        }


@app.post("/webhooks/{gateway}")
async def hosted_hook(req: Request, gateway: str):
    if gateway not in ("paypal", "stripe") or not alternative.enabled(gateway):
        raise HTTPException(404)
    try:
        if gateway == "stripe" and not alternative.stripe_signed(
            await req.body(), req.headers.get("stripe-signature", "")
        ):
            raise HTTPException(403)
        event = await req.json()
        if gateway == "paypal":
            async with httpx.AsyncClient(timeout=6) as client:
                if not await alternative.paypal_signed(client, req.headers, event):
                    raise HTTPException(403)
            resource = event["resource"]
            topic = event["event_type"]
            remote = (
                resource.get("supplementary_data", {})
                .get("related_ids", {})
                .get("order_id")
                or resource["id"]
            )
            payment = (
                resource.get("supplementary_data", {})
                .get("related_ids", {})
                .get("capture_id")
                or resource["id"]
            )
            adverse = topic in (
                "PAYMENT.CAPTURE.REVERSED",
                "PAYMENT.CAPTURE.REFUNDED",
                "CUSTOMER.DISPUTE.CREATED",
            )
            if topic == "CUSTOMER.DISPUTE.CREATED":
                payment = resource["disputed_transactions"][0]["seller_transaction_id"]
        else:
            require(event["livemode"] is False)
            topic = event["type"]
            resource = event["data"]["object"]
            remote = resource["id"]
            payment = resource.get("payment_intent") or remote
            adverse = topic in (
                "charge.refunded",
                "charge.dispute.created",
                "refund.created",
            )
        require(
            all(
                isinstance(x, str) and 0 < len(x) <= 200
                for x in (remote, payment, event["id"], topic)
            )
        )
    except (TypeError, ValueError, KeyError, IndexError):
        raise HTTPException(400)
    async with session.begin() as db:
        added = await db.scalar(
            put(inbox, remote=remote, request=gateway + ":" + event["id"])
            .on_conflict_do_nothing()
            .returning(inbox.c.id)
        )
        if added:
            o = (
                await db.execute(
                    select(orders)
                    .where(
                        scope(orders),
                        orders.c.gateway == gateway,
                        (orders.c.remote == remote) | (orders.c.payment_id == payment),
                    )
                    .with_for_update()
                )
            ).first()
            if o:
                if adverse and o.state in ("available", "delivered", "requested"):
                    await change(db, o, "review")
                elif o.state in ("pending", "expired", "approved"):
                    await db.execute(
                        update(orders).where(row(orders, o.id)).values(next_run=now())
                    )
                await db.execute(log(None, gateway + ":" + topic, o.id))
                await db.execute(
                    update(inbox).where(row(inbox, added)).values(handled=True)
                )
    return {"ok": True}
