import asyncio
import hmac
import time
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import func, select, update

from commerce.application import (
    create,
    encrypt,
    expire,
    load,
    locked,
    now,
    put,
    redeem,
    refund,
    reserve,
    row,
    scope,
    settle,
)
from commerce.core import cfg
from commerce.domain import Conflict, quote, split
from commerce.infrastructure import coupons, engine, ledger, orders, session
from commerce.providers import signed, validate
from commerce.workers import tick


def uid():
    return str(uuid4())


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(cfg, "guild", uuid4().int >> 68)
    monkeypatch.setattr(cfg, "seller", "123")
    monkeypatch.setattr(cfg, "mp_token", "TEST-fixture")
    monkeypatch.setattr(cfg, "manager", 2)
    monkeypatch.setattr(cfg, "finance", 3)


def test_money():
    pix, credit = quote(1990, 2, 10, 500)
    assert (pix, credit, pix + credit) == (3082, 500, 3582)
    assert split(pix, 2) == [1541, 1541] and split(credit, 2) == [250, 250]
    for i in range(500):
        assert sum(split(i, 3)) == i


def test_signature():
    ts = int(time.time())
    sig = hmac.digest(b"x", f"id:ord1;request-id:req;ts:{ts};".encode(), "sha256").hex()
    header = f"ts={ts},v1={sig}"
    assert signed("ORD1", "req", header, "x")
    assert not signed("ORD2", "req", header, "x")


async def product():
    p = await create(2, "Python", 1990)
    await load(2, p, ["SINTETICA"])
    return p


async def test_last():
    p = await product()
    barrier = asyncio.Barrier(50)

    async def buy(i):
        await barrier.wait()
        return await reserve(i, p, 1, 1990, None, uid())

    results = await asyncio.gather(
        *(buy(i) for i in range(50, 100)), return_exceptions=True
    )
    assert sum(isinstance(x, Conflict) for x in results) == 49
    assert sum(hasattr(x, "buyer") for x in results) == 1


async def test_sale(monkeypatch):
    from datetime import timedelta

    from commerce.infrastructure import inbox, sessions
    from commerce.web import app, cookie, csrf

    monkeypatch.setattr(cfg, "account", "fixture")
    monkeypatch.setattr(cfg, "mp_secret", "secret")
    sid = uid()
    p = await product()
    async with session.begin() as db:
        await db.execute(put(coupons, code="DEZ", percent=10, remaining=1))
    key = uid()

    async def buy():
        return await reserve(8, p, 1, 1990, "DEZ", key)

    a, b = await asyncio.gather(buy(), buy())
    assert a.id == b.id and a.amount == 1791
    with pytest.raises(Conflict):
        await reserve(8, p, 2, 1990, "DEZ", key)
    remote = "ORD" + uuid4().hex
    async with session.begin() as db:
        await db.execute(
            put(sessions, id=sid, actor=8, expires=now() + timedelta(minutes=5))
        )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=cfg.origin,
        cookies={cookie: sid},
        headers={"Origin": cfg.origin},
    ) as api:
        res = await api.post(
            "/action",
            data={
                "op": "pix",
                "target": key,
                "accepted": "true",
                "email": "test@example.org",
                "csrf_token": csrf(sid),
            },
        )
        assert res.status_code == 303
        ts = int(time.time())
        sig = hmac.digest(
            b"secret", f"id:{remote.lower()};request-id:req;ts:{ts};".encode(), "sha256"
        ).hex()

        async def notify():
            return await api.post(
                "/webhooks/mercadopago/fixture?data.id=" + remote,
                json={"type": "order", "data": {"id": remote}},
                headers={"x-signature": f"ts={ts},v1={sig}", "x-request-id": "req"},
            )

        responses = await asyncio.gather(*(notify() for _ in range(100)))
        assert all(r.status_code == 200 for r in responses)
    status = dict(status="processed", status_detail="accredited")
    data = dict(
        id=remote,
        external_reference=key,
        user_id=123,
        live_mode=False,
        currency="BRL",
        total_amount="17.91",
        total_paid_amount="17.91",
        transactions=dict(
            payments=[
                dict(
                    amount="17.91",
                    payment_method=dict(id="pix", type="bank_transfer"),
                    **status,
                )
            ]
        ),
        **status,
    )

    def mock(req):
        if req.method == "POST":
            assert req.headers["X-Idempotency-Key"] == key
        return httpx.Response(200, json=data)

    async with httpx.AsyncClient(transport=httpx.MockTransport(mock)) as client:
        assert await tick(client)
        await engine.dispose()
        assert any(await asyncio.gather(tick(client), tick(client)))
    async with session.begin() as db:
        assert (
            await db.scalars(select(inbox.c.handled).where(scope(inbox)))
        ).all() == [True]
    for field, value in [
        ("currency", "USD"),
        ("total_paid_amount", "0"),
        ("user_id", 42),
        ("live_mode", True),
    ]:
        with pytest.raises(Conflict):
            validate(
                SimpleNamespace(remote=remote, id=key, amount=1791),
                {**data, field: value},
            )

    async def replay():
        async with session.begin() as db:
            await settle(db, await locked(db, key), remote)

    await asyncio.gather(*(replay() for _ in range(100)))
    async with session.begin() as db:
        assert (
            await db.scalar(select(func.sum(ledger.c.amount)).where(scope(ledger)))
            == 1791
        )
    with pytest.raises(Conflict):
        await redeem(9, key)
    assert await redeem(8, key) == await redeem(8, key) == ["SINTETICA"]
    await refund(8, key, "teste")
    with pytest.raises(Conflict):
        await refund(8, key)
    await refund(3, key)
    with pytest.raises(Conflict):
        await redeem(8, key)


async def test_late():
    p = await product()
    key = uid()
    await reserve(8, p, 1, 1990, None, key)
    remote = uid()
    async with session.begin() as db:
        await db.execute(
            update(orders)
            .where(row(orders, key))
            .values(state="pending", remote=remote, expires=now())
        )
        await expire(db, await locked(db, key))
    await reserve(9, p, 1, 1990, None, uid())
    async with session.begin() as db:
        await settle(db, await locked(db, key), remote)
    with pytest.raises(Conflict):
        await redeem(8, key)


async def test_web(monkeypatch):
    from datetime import timedelta

    from commerce.infrastructure import inbox, sessions
    from commerce.web import app, cookie, csrf

    sid = uid()
    async with session.begin() as db:
        await db.execute(
            put(sessions, id=sid, actor=2, expires=now() + timedelta(minutes=5))
        )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=cfg.origin,
        cookies={cookie: sid},
        headers={"Origin": cfg.origin},
    ) as c:
        assert "Gerenciar" in (await c.get("/")).text
        assert (await c.get("/closing.csv")).text.startswith("data_sp;pedido")
        data = dict(op="create", name="<script>", price=1990, csrf_token="x")
        assert (await c.post("/action", data=data)).status_code == 409
        data["csrf_token"] = csrf(sid)
        assert (await c.post("/action", data=data)).status_code == 303
        assert "&lt;script&gt;" in (await c.get("/")).text
        assert (
            await c.post("/action", data=dict(op="logout", csrf_token=csrf(sid)))
        ).status_code == 303
        assert (await c.post("/action", data=data)).status_code == 401
        monkeypatch.setattr(cfg, "account", "test")
        monkeypatch.setattr(cfg, "mp_secret", "secret")
        path = "/webhooks/mercadopago/test?data.id=ORD"
        payload = {"type": "order", "data": {"id": "ORD"}}
        assert (await c.post(path, json=payload)).status_code == 403
        ts = int(time.time())
        sig = hmac.digest(
            b"secret", f"id:ord;request-id:req;ts:{ts};".encode(), "sha256"
        ).hex()
        headers = {"x-request-id": "req", "x-signature": f"ts={ts},v1={sig}"}
        for _ in range(2):
            assert (
                await c.post(path, json=payload, headers=headers)
            ).status_code == 200
        async with session.begin() as db:
            assert (
                await db.scalar(
                    select(func.count()).select_from(inbox).where(scope(inbox))
                )
                == 1
            )


async def test_commands():
    from commerce.discord_app import Bot, guild

    async with Bot() as bot:
        await bot.setup_hook()
        assert not bot.intents.message_content
        assert "checkout" in [c.name for c in bot.tree.get_commands(guild=guild)]
        assert bot.persistent_views


@pytest.mark.parametrize("width", [390, 1280])
async def test_browser(width):
    import shutil
    from datetime import timedelta

    from playwright.async_api import async_playwright

    from commerce.infrastructure import sessions
    from commerce.web import app, cookie

    await product()
    sid = uid()
    async with session.begin() as db:
        await db.execute(
            put(sessions, id=sid, actor=8, expires=now() + timedelta(minutes=5))
        )
    async with (
        async_playwright() as pw,
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            follow_redirects=True,
            cookies={cookie: sid},
        ) as c,
    ):
        browser = await pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = await browser.new_page(viewport={"width": width, "height": 840})

        async def route(r):
            req = r.request
            response = await c.request(
                req.method,
                req.url,
                content=req.post_data_buffer,
                headers=await req.all_headers(),
            )
            await r.fulfill(
                status=response.status_code,
                headers=dict(response.headers),
                body=response.content,
            )

        await page.route("**/*", route)
        page.set_default_timeout(5000)
        await page.goto(cfg.origin)
        assert await page.evaluate("document.body.scrollWidth<=innerWidth")
        await page.get_by_role("checkbox").check()
        await page.get_by_role("button", name="Reservar").click()
        await page.get_by_text("Reservado", exact=False).first.wait_for()
        await page.get_by_role("button", name="Cancelar").click()
        await page.get_by_text("Cancelado", exact=False).first.wait_for()
        await browser.close()


async def test_scope(monkeypatch):
    p = await product()
    with pytest.raises(Conflict):
        await load(8, p, ["nova"])
    with pytest.raises(Conflict):
        await reserve(8, p, 1, 100, None, uid())
    monkeypatch.setattr(cfg, "guild", cfg.guild + 1)
    with pytest.raises(Conflict):
        await reserve(8, p, 1, 1990, None, uid())
    with pytest.raises(Conflict):
        await load(2, p, ["nova"])


async def test_cancel_coupon():
    p = await product()
    async with session.begin() as db:
        await db.execute(put(coupons, code="OFF", percent=50, remaining=1))
    o = await reserve(8, p, 1, 1990, "OFF", uid())
    async with session.begin() as db:
        await expire(db, await locked(db, o.id), 8)
    with pytest.raises(Conflict):
        async with session.begin() as db:
            await expire(db, await locked(db, o.id), 8)
    assert (await reserve(9, p, 1, 1990, "OFF", uid())).amount == 995


async def test_timeout():
    p = await product()
    o = await reserve(8, p, 1, 1990, None, uid())
    async with session.begin() as db:
        await db.execute(
            update(orders)
            .where(row(orders, o.id))
            .values(state="creating", email=encrypt("test@example.org"))
        )
    calls = []

    def send(req):
        calls.append(req.headers["X-Idempotency-Key"])
        if len(calls) == 1:
            raise httpx.ReadTimeout("fixture")
        return httpx.Response(
            200, json=dict(id="ORD" + uuid4().hex, external_reference=o.id)
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
        assert await tick(client)
        async with session.begin() as db:
            await db.execute(
                update(orders).where(row(orders, o.id)).values(next_run=now())
            )
        assert await tick(client)
        assert calls == [o.id, o.id]


async def test_multicart(monkeypatch):
    from datetime import timedelta

    from commerce.application import balance, edit_cart, enroll
    from commerce.infrastructure import rewards, stock

    monkeypatch.setattr(cfg, "affiliate_percent", 10)
    monkeypatch.setattr(cfg, "cashback_percent", 5)
    partner = await enroll(9)
    p = await product()
    q = await create(2, "Extra", 1000)
    v = await edit_cart(8, p, 1, None)
    v2 = await edit_cart(8, q, 1, v)
    with pytest.raises(Conflict):
        await reserve(8, None, None, None, None, v)
    with pytest.raises(Conflict):
        await reserve(8, None, None, None, None, v2)
    async with session.begin() as db:
        assert not await db.scalar(select(stock.c.purchase).where(scope(stock)))
    await load(2, q, ["extra"])
    o = await reserve(8, None, None, None, None, v2, referral=partner)
    assert o.amount == 2990 and len(o.lines) == 2
    async with session.begin() as db:
        remote = uid()
        await db.execute(
            update(orders)
            .where(row(orders, o.id))
            .values(state="pending", remote=remote)
        )
        await settle(db, await locked(db, o.id), remote)
        assert await balance(db, 8) == 0
        await db.execute(
            update(rewards)
            .where(scope(rewards))
            .values(available=now() - timedelta(seconds=1))
        )
        assert await balance(db, 8) == 149 and await balance(db, 9, True) == 299
    assert sorted(await redeem(8, o.id)) == ["SINTETICA", "extra"]
    await load(2, q, ["1", "2"])

    async def spend():
        return await reserve(8, q, 1, 1000, None, uid(), credit=149)

    results = await asyncio.gather(spend(), spend(), return_exceptions=True)
    assert sum(isinstance(x, Conflict) for x in results) == 1
    assert sum(getattr(x, "amount", 0) for x in results) == 851


async def test_reconcile_refunds(monkeypatch):
    import json

    monkeypatch.setattr(cfg, "refund_enabled", True)
    p = await product()
    o = await reserve(8, p, 1, 1990, None, uid())
    remote = "ORD" + uuid4().hex
    async with session.begin() as db:
        await db.execute(
            update(orders)
            .where(row(orders, o.id))
            .values(remote=remote, state="pending", payment_id="PAY")
        )
        await settle(db, await locked(db, o.id), remote)
    await refund(8, o.id, "teste")
    await refund(3, o.id, reject=True)
    assert await redeem(8, o.id) == ["SINTETICA"]
    results = await asyncio.gather(
        refund(8, o.id, "meia", 995),
        refund(8, o.id, "meia", 995),
        return_exceptions=True,
    )
    assert sum(isinstance(x, Conflict) for x in results) == 1
    seen = set()

    def mock(req):
        if req.method == "POST":
            assert req.url.path.endswith("/refund") and json.loads(req.content) == {
                "transactions": [{"id": "PAY", "amount": "9.95"}]
            }
            seen.add(req.headers["X-Idempotency-Key"])
            if len(seen) == 1:
                raise httpx.ReadTimeout("resposta perdida")
            return httpx.Response(201, json={})
        n = len(seen)
        payment = dict(
            id="PAY",
            amount="19.90",
            payment_method=dict(id="pix", type="bank_transfer"),
            refunded_amount=["0.00", "9.95", "19.90"][n],
            status="processed",
            status_detail="accredited",
        )
        return httpx.Response(
            200,
            json=dict(
                id=remote,
                user_id=123,
                live_mode=False,
                external_reference=o.id,
                currency="BRL",
                total_amount="19.90",
                total_paid_amount="19.90",
                status=["processed", "partially_refunded", "refunded"][n],
                status_detail="accredited",
                transactions=dict(
                    payments=[payment],
                    refunds=[
                        dict(id=str(k), status="processed", amount="9.95")
                        for k in range(n)
                    ],
                ),
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(mock)) as client:
        for n in [1, 2]:
            if n == 2:
                with pytest.raises(Conflict):
                    await refund(8, o.id, "excesso", 996)
                await refund(8, o.id, "restante")
            await refund(3, o.id)
            assert await tick(client)
            async with session.begin() as db:
                assert (await locked(db, o.id)).state == "approved"
                await db.execute(
                    update(orders).where(row(orders, o.id)).values(next_run=now())
                )
            assert any(await asyncio.gather(tick(client), tick(client)))
            async with session.begin() as db:
                assert (
                    await db.scalar(
                        select(func.sum(ledger.c.amount)).where(scope(ledger))
                    )
                    == 1990 - n * 995
                )
    assert len(seen) == 2
    with pytest.raises(Conflict):
        await redeem(8, o.id)


@pytest.mark.parametrize("gateway", ["stripe", "paypal"])
async def test_hosted(monkeypatch, gateway):
    from commerce.providers.alternative import result, safe_link

    for k, v in dict(
        stripe_key="sk_test_fake",
        stripe_account="acct",
        paypal_id="fixture",
        paypal_secret="fixture",
        paypal_merchant="seller",
    ).items():
        monkeypatch.setattr(cfg, k, v)
    p = await product()
    o = await reserve(8, p, 1, 1990, None, uid())
    async with session.begin() as db:
        await db.execute(
            update(orders)
            .where(row(orders, o.id))
            .values(gateway=gateway, state="creating")
        )
    remote = uuid4().hex
    value = dict(currency_code="BRL", value="19.90")
    unit = dict(
        reference_id=o.id,
        payee=dict(merchant_id="seller"),
        amount=value,
        payments=dict(captures=[dict(id="cap", amount=value, status="COMPLETED")]),
    )
    stripe = dict(
        id=remote,
        mode="payment",
        client_reference_id=o.id,
        livemode=False,
        status="complete",
        payment_status="paid",
        amount_total=1990,
        currency="brl",
        payment_intent=dict(
            id="pi",
            status="succeeded",
            amount_received=1990,
            currency="brl",
            latest_charge=dict(paid=True, disputed=False, amount_refunded=0),
        ),
    )
    paypal = dict(
        id=remote, intent="CAPTURE", status="COMPLETED", purchase_units=[unit]
    )
    captured = False

    def mock(req):
        nonlocal captured
        if req.url.path.endswith("token"):
            return httpx.Response(200, json=dict(access_token="fixture"))
        if req.url.path.endswith("account"):
            return httpx.Response(200, json=dict(id="acct"))
        if req.url.path.endswith("/capture"):
            captured = True
        if gateway == "paypal" and not captured:
            return httpx.Response(200, json={**paypal, "status": "APPROVED"})
        return httpx.Response(200, json=stripe if gateway == "stripe" else paypal)

    async with httpx.AsyncClient(transport=httpx.MockTransport(mock)) as client:
        assert await tick(client)
        assert await tick(client)
    assert await redeem(8, o.id) == ["SINTETICA"]
    with pytest.raises(Conflict):
        safe_link(gateway, "https://example.org")
    async with session.begin() as db:
        order = await locked(db, o.id)
        with pytest.raises(Conflict):
            result(
                order,
                (
                    {**stripe, "amount_total": 1}
                    if gateway == "stripe"
                    else {
                        **paypal,
                        "purchase_units": [
                            {**unit, "payee": dict(merchant_id="other")}
                        ],
                    }
                ),
            )


async def paid_product(pid):
    o = await reserve(8, pid, 1, 1990, None, uid())
    async with session.begin() as db:
        remote = uid()
        await db.execute(
            update(orders)
            .where(row(orders, o.id))
            .values(state="pending", remote=remote)
        )
        await settle(db, await locked(db, o.id), remote)
    return o.id


async def test_file(monkeypatch):
    from commerce.application import download

    with pytest.raises(Conflict):
        await create(2, "TXT", 1990, kind="file", asset="dados")
    monkeypatch.setattr(cfg, "files_enabled", True)
    pid = await create(2, "TXT", 1990, kind="file", asset="dados")
    key = await paid_product(pid)
    with pytest.raises(Conflict):
        await download(9, key, pid)
    assert await download(8, key, pid) == "dados"
    await refund(8, key, "teste")
    with pytest.raises(Conflict):
        await download(8, key, pid)


@pytest.mark.parametrize("existing", [True, False])
async def test_roles(monkeypatch, existing):
    from commerce.discord_app.roles import consume
    from commerce.infrastructure import grants

    monkeypatch.setattr(cfg, "allowed_roles", "4321")

    class Role:
        id = 4321
        managed = False
        permissions = SimpleNamespace(value=0)

        def is_default(self):
            return False

        def __lt__(self, other):
            return True

    role = Role()

    class Member:
        bot = False
        top_role = 1
        roles = [role] if existing else []

        async def add_roles(self, r, **kw):
            self.roles.append(r)

        async def remove_roles(self, r, **kw):
            self.roles.remove(r)

    member = Member()

    async def fetch(uid):
        return member

    guild = SimpleNamespace(
        id=cfg.guild,
        get_role=lambda i: role,
        fetch_member=fetch,
        channels=[],
        me=SimpleNamespace(
            guild_permissions=SimpleNamespace(manage_roles=True), top_role=10
        ),
    )
    p = await create(2, "Plano", 1990, kind="role", role_id=4321, days=7)
    a, b = await paid_product(p), await paid_product(p)
    assert await consume(guild) and await consume(guild)
    for key in [a, b]:
        async with session.begin() as db:
            await db.execute(
                update(grants)
                .where(scope(grants), grants.c.purchase == key)
                .values(expires=now())
            )
        assert await consume(guild)
        assert (role in member.roles) == (key == a or existing)


async def test_signatures(monkeypatch):
    from datetime import datetime, timezone

    from commerce.providers.alternative import paypal_signed, stripe_signed

    monkeypatch.setattr(cfg, "stripe_webhook", "test")
    monkeypatch.setattr(cfg, "paypal_webhook", "WH-test")
    ts = str(int(time.time()))
    sig = hmac.digest(b"test", ts.encode() + b".{}", "sha256").hex()
    head = f"t={ts},v1={sig}"
    assert stripe_signed(b"{}", head) and not stripe_signed(b"{ }", head)
    headers = {
        "paypal-transmission-time": datetime.now(timezone.utc).isoformat(),
        "paypal-cert-url": "https://api.sandbox.paypal.com/v1/notifications/certs/test",
        "paypal-auth-algo": "SHA256withRSA",
        "paypal-transmission-id": "id",
        "paypal-transmission-sig": "sig",
    }

    def mock(req):
        if req.url.path.endswith("token"):
            return httpx.Response(200, json={"access_token": "fixture"})
        assert req.url.path.endswith("verify-webhook-signature")
        return httpx.Response(200, json={"verification_status": "SUCCESS"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(mock)) as client:
        assert await paypal_signed(client, headers, {})
        headers["paypal-cert-url"] = "https://example.org/"
        assert not await paypal_signed(client, headers, {})


async def test_payout(monkeypatch):
    from commerce.application import balance, payout_review, withdrawal
    from commerce.infrastructure import payouts, rewards

    monkeypatch.setattr(cfg, "affiliate_percent", 10)
    key = await paid_product(await product())
    async with session.begin() as db:
        await db.execute(
            put(
                rewards,
                purchase=key,
                buyer=9,
                amount=199,
                kind="affiliate",
                available=now(),
            )
        )
    results = await asyncio.gather(
        withdrawal(9, 199, uid()), withdrawal(9, 199, uid()), return_exceptions=True
    )
    assert sum(isinstance(x, Conflict) for x in results) == 1
    async with session.begin() as db:
        i = await db.scalar(select(payouts.c.id).where(scope(payouts)))
        assert await balance(db, 9, True) == 0
    with pytest.raises(Conflict):
        await payout_review(9, i, "fake")
    await payout_review(3, i)
    new = uid()
    await withdrawal(9, 199, new)
    await withdrawal(9, 199, new)
    await payout_review(3, new, "comprovante sintético")
    with pytest.raises(Conflict):
        await payout_review(3, new, "outro")


async def test_oauth_privacy(monkeypatch):
    from datetime import timedelta
    from urllib.parse import parse_qs, urlsplit

    from commerce.infrastructure import privacy, sessions
    from commerce.web import app, cookie, csrf

    for name in ("client_id", "client_secret", "bot_token"):
        monkeypatch.setattr(cfg, name, "fixture")
    client = httpx.AsyncClient
    calls = []

    def discord_mock(req):
        calls.append(req.url.path)
        if req.url.path.endswith("token"):
            return httpx.Response(200, json={"access_token": "fixture"})
        if req.url.path.endswith("@me"):
            return httpx.Response(200, json={"id": "8"})
        return httpx.Response(200, json={"pending": False})

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda: client(transport=httpx.MockTransport(discord_mock)),
    )
    async with client(transport=httpx.ASGITransport(app=app), base_url=cfg.origin) as c:
        login = await c.get("/login")
        state = parse_qs(urlsplit(login.headers["location"]).query)["state"][0]
        params = {"code": "fixture", "iss": "https://evil.invalid", "state": state}
        assert (await c.get("/callback", params=params)).status_code == 409
        assert not calls
        params["iss"] = "https://discord.com"
        assert (await c.get("/callback", params=params)).status_code == 303
        sid = c.cookies[cookie]
        assert sid != state
        async with client(
            transport=httpx.ASGITransport(app=app),
            base_url=cfg.origin,
            cookies={cookie: state},
        ) as replay:
            assert (await replay.get("/callback", params=params)).status_code == 409
        assert len(calls) == 3
        p = await product()
        other = await reserve(9, p, 1, 1990, None, uid())
        data = await c.get("/me.json")
        assert data.json()["discord"] == "8" and other.id not in data.text
        async with session.begin() as db:
            await db.execute(
                put(sessions, actor=8, expires=now() + timedelta(minutes=5))
            )
        assert (
            await c.post(
                "/action",
                headers={"Origin": cfg.origin},
                data={"op": "privacy", "body": "exclusão", "csrf_token": csrf(sid)},
            )
        ).status_code == 200
        assert (await c.get("/me.json")).status_code == 401
        async with session.begin() as db:
            assert not await db.scalar(select(sessions.c.id).where(scope(sessions)))
            assert await db.scalar(select(privacy.c.buyer).where(scope(privacy))) == 8


async def test_web_basket():
    from datetime import timedelta

    from commerce.application import cart
    from commerce.infrastructure import sessions
    from commerce.web import app, cookie, csrf

    sid = uid()
    async with session.begin() as db:
        await db.execute(
            put(sessions, id=sid, actor=8, expires=now() + timedelta(minutes=5))
        )
    p = await product()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=cfg.origin,
        cookies={cookie: sid},
        headers={"Origin": cfg.origin},
    ) as c:
        assert (
            await c.post(
                "/action", data=dict(op="cart", target=p, csrf_token=csrf(sid))
            )
        ).status_code == 303
        assert "Revisar total" in (await c.get("/")).text
        async with session.begin() as db:
            v = (await cart(db, 8)).version
        assert (
            await c.post(
                "/action",
                data=dict(op="basket", key=v, accepted="true", csrf_token=csrf(sid)),
            )
        ).status_code == 303
        assert "Reservado" in (await c.get("/")).text


async def test_credit_reversal():
    from commerce.application import balance, confirm_refund
    from commerce.infrastructure import refunds, rewards

    original = await paid_product(await product())
    p = await create(2, "Curso", 1990)
    await load(2, p, ["one", "two"])
    async with session.begin() as db:
        await db.execute(put(coupons, code="DEZ", percent=10, remaining=1))
        await db.execute(
            put(
                rewards,
                buyer=8,
                purchase=original,
                kind="cashback",
                amount=500,
                available=now(),
            )
        )
    o = await reserve(8, p, 2, 1990, "DEZ", uid(), credit=500)
    assert o.amount == 3082
    async with session.begin() as db:
        remote = uid()
        await db.execute(
            update(orders)
            .where(row(orders, o.id))
            .values(state="pending", remote=remote)
        )
        await settle(db, await locked(db, o.id), remote)
        assert await balance(db, 8) == 0
    for n in [1, 2]:
        await refund(8, o.id, "devolver", 1541)
        await refund(3, o.id)
        async with session.begin() as db:
            r = (
                await db.execute(
                    select(refunds).where(
                        scope(refunds), refunds.c.status == "approved"
                    )
                )
            ).one()
            await confirm_refund(db, await locked(db, o.id), r, uid())
            assert await balance(db, 8) == 250 * n
            with pytest.raises(Conflict):
                await confirm_refund(db, await locked(db, o.id), r, uid())
