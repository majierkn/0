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
