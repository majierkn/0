import asyncio
import logging
import random
import re
from datetime import timedelta

import httpx
from sqlalchemy import and_, or_, select, update

from commerce.application import (
    change,
    encrypt,
    expire,
    locked,
    now,
    row,
    scope,
    settle,
)
from commerce.domain import require
from commerce.infrastructure import inbox, orders, session
from commerce.providers import request, validate


async def tick(client):
    c = orders.c
    async with session.begin() as db:
        t = now()
        due = or_(
            and_(c.state == "reserved", c.expires <= t),
            and_(
                c.state.in_(["creating", "pending", "expired"]),
                c.next_run <= t,
                or_(c.remote.is_not(None), c.email.is_not(None)),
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
        if o.state != "expired" and o.expires <= t:
            await expire(db, o)
            return True
        if o.state == "expired" and not o.remote:
            await change(db, o, "review")
            return True
        lease = t + timedelta(seconds=60)
        await db.execute(update(orders).where(row(orders, o.id)).values(next_run=lease))
    try:
        data = await request(client, o)
        if not o.remote:
            require(
                re.fullmatch("[A-Za-z0-9]{1,100}", data["id"])
                and data["external_reference"] == o.id
            )
        else:
            paid, qr = validate(o, data)
    except Exception as exc:
        async with session.begin() as db:
            current = await locked(db, o.id)
            if current.next_run == lease:
                retry = now() + timedelta(
                    seconds=min(900, 2 ** min(o.attempts + 2, 10)) + random.random()
                )
                if o.attempts >= 10 and current.state != "expired":
                    retry = current.expires
                await change(
                    db,
                    current,
                    (
                        current.state
                        if o.attempts < 10 or current.state != "expired"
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
        if not o.remote:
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


async def run():
    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            try:
                if not await tick(client):
                    await asyncio.sleep(2)
            except Exception as exc:
                logging.error("worker %s", type(exc).__name__)
                await asyncio.sleep(5)
