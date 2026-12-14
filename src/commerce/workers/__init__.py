import asyncio
import logging
import random
import re
from datetime import timedelta

import httpx
from sqlalchemy import and_, delete, or_, select, update

from commerce.application import (
    change,
    confirm_refund,
    encrypt,
    expire,
    locked,
    now,
    refunded,
    row,
    scope,
    settle,
)
from commerce.core import cfg
from commerce.domain import require
from commerce.infrastructure import carts, inbox, orders, refunds, session, sessions
from commerce.providers import alternative, request, returns, validate


async def tick(client):
    c = orders.c
    async with session.begin() as db:
        t = now()
        due = or_(
            and_(c.state == "approved", c.next_run <= t, cfg.refund_enabled),
            and_(c.state == "reserved", c.expires <= t),
            and_(
                c.state.in_(["creating", "pending", "expired"]),
                c.next_run <= t,
                or_(c.remote.is_not(None), c.email.is_not(None), c.state == "creating"),
            ),
        )
        o = (
            await db.execute(
                select(orders)
                .where(scope(orders), due)
                .order_by(c.next_run)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
        ).first()
        if not o:
            return False
        if o.state not in ("approved", "expired") and o.expires <= t:
            await expire(db, o)
            return True
        if o.state == "expired" and not o.remote:
            await change(db, o, "review")
            return True
        if o.state == "approved":
            r = (
                await db.execute(
                    select(refunds).where(
                        scope(refunds),
                        refunds.c.purchase == o.id,
                        refunds.c.status.in_(["approved", "sent"]),
                    )
                )
            ).first()
            if not r:
                await change(db, o, "review")
                return True
            before = await refunded(db, o.id)
            previous = set(
                await db.scalars(
                    select(refunds.c.remote).where(
                        scope(refunds),
                        refunds.c.purchase == o.id,
                        refunds.c.status == "confirmed",
                    )
                )
            )
        lease = t + timedelta(seconds=60)
        await db.execute(update(orders).where(row(orders, o.id)).values(next_run=lease))
    try:
        payment_id = None
        if o.state == "approved":
            remote, confirmed = await returns.process(client, o, r, before, previous)
        elif o.gateway != "pix":
            data = await alternative.checkout(client, o)
            if o.remote:
                paid, qr, payment_id = alternative.result(o, data)
        elif not o.remote:
            data = await request(client, o)
            require(
                re.fullmatch("[A-Za-z0-9]{1,100}", data["id"])
                and data["external_reference"] == o.id
            )
        else:
            data = await request(client, o)
            paid, qr = validate(o, data)
            payment_id = data["transactions"]["payments"][0].get("id")
    except Exception as exc:
        async with session.begin() as db:
            current = await locked(db, o.id)
            if current.next_run == lease:
                retry = now() + timedelta(
                    seconds=min(900, 2 ** min(o.attempts + 2, 10)) + random.random()
                )
                if o.attempts >= 10 and current.state not in ("expired", "approved"):
                    retry = current.expires
                await change(
                    db,
                    current,
                    (
                        current.state
                        if o.attempts < 10
                        or current.state not in ("expired", "approved")
                        else "review"
                    ),
                    attempts=o.attempts + 1,
                    next_run=retry,
                )
        logging.warning("consulta falhou %s %s", o.id, type(exc).__name__)
        return True
    async with session.begin() as db:
        current = await locked(db, o.id)
        if current.next_run != lease or current.state != o.state:
            return True
        if o.state == "approved":
            if confirmed:
                await confirm_refund(db, current, r, remote)
            elif o.attempts >= 30:
                await change(db, current, "review")
            else:
                await db.execute(
                    update(refunds)
                    .where(row(refunds, r.id))
                    .values(remote=remote, status="sent")
                )
                await db.execute(
                    update(orders)
                    .where(row(orders, o.id))
                    .values(
                        next_run=now() + timedelta(seconds=30), attempts=o.attempts + 1
                    )
                )
        elif not o.remote:
            await change(
                db,
                current,
                "pending" if o.state == "creating" else "expired",
                remote=data["id"],
                next_run=now(),
                attempts=0,
                email=None,
            )
        else:
            if paid:
                await db.execute(
                    update(orders)
                    .where(row(orders, o.id))
                    .values(payment_id=payment_id)
                )
                await settle(db, current, o.remote)
            else:
                await db.execute(
                    update(orders)
                    .where(row(orders, o.id))
                    .values(
                        next_run=now()
                        + timedelta(seconds=30 if o.state == "pending" else 900),
                        attempts=0,
                        qr=encrypt(qr) if qr and o.state == "pending" else None,
                    )
                )
            await db.execute(
                update(inbox)
                .where(scope(inbox), inbox.c.remote == o.remote, inbox.c.created <= t)
                .values(handled=True)
            )
    return True


async def purge():
    async with session.begin() as db:
        for table in (carts, sessions):
            ids = (
                select(table.c.id)
                .where(scope(table), table.c.expires <= now())
                .limit(500)
                .with_for_update(skip_locked=True)
            )
            await db.execute(delete(table).where(scope(table), table.c.id.in_(ids)))


async def run():
    cleanup = now()
    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            try:
                if cleanup <= now():
                    await purge()
                    cleanup = now() + timedelta(minutes=5)
                if not await tick(client):
                    await asyncio.sleep(2)
            except Exception as exc:
                logging.error("worker %s", type(exc).__name__)
                await asyncio.sleep(5)
