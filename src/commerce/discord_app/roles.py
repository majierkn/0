"""Consumidor único no bot da guild. Falhas ambíguas exigem revisão."""

import asyncio
import logging

from sqlalchemy import and_, or_, select, update

from commerce.application import allowed_role, log, now, row, scope
from commerce.core import cfg
from commerce.domain import require
from commerce.infrastructure import grants, orders, session


def safe_role(guild, role):
    require(
        guild.id == cfg.guild
        and role
        and allowed_role(role.id)
        and not role.managed
        and not role.is_default()
        and role.permissions.value == 0
        and guild.me.guild_permissions.manage_roles
        and guild.me.top_role > role,
        "Cargo fora da lista, privilegiado ou hierarquia insuficiente",
    )
    for channel in guild.channels:
        allow, _ = channel.overwrites_for(role).pair()
        require(allow.value == 0, "Cargo com permissões de canal")


async def consume(guild):
    g = grants.c
    active = orders.c.state.in_(["available", "delivered"])
    async with session.begin() as db:
        joined = grants.join(
            orders, and_(orders.c.guild == g.guild, orders.c.id == g.purchase)
        )
        due = or_(
            and_(g.status == "pending", active),
            and_(
                g.status.in_(["pending", "active"]),
                or_(g.expires <= now(), orders.c.state == "refunded"),
            ),
        )
        item = (
            await db.execute(
                select(grants, orders.c.state)
                .select_from(joined)
                .where(scope(grants), due)
                .order_by(g.created)
                .limit(1)
                .with_for_update()
            )
        ).first()
        if not item:
            return False
        revoke = item.state == "refunded" or bool(
            item.expires and item.expires <= now()
        )
        other = (
            await db.execute(
                select(grants)
                .where(
                    scope(grants),
                    g.id != item.id,
                    g.buyer == item.buyer,
                    g.role_id == item.role_id,
                    g.status == "active",
                )
                .limit(1)
                .with_for_update()
            )
        ).first()
        if revoke and (other or not item.owned):
            if other and item.owned:
                await db.execute(
                    update(grants).where(row(grants, other.id)).values(owned=True)
                )
            await db.execute(
                update(grants)
                .where(row(grants, item.id))
                .values(status="closed", owned=False)
            )
            return True
        await db.execute(
            update(grants).where(row(grants, item.id)).values(status="processing")
        )
    status = "review"
    owned = False
    try:
        role = guild.get_role(item.role_id)
        safe_role(guild, role)
        member = await guild.fetch_member(item.buyer)
        require(not member.bot and member.top_role < guild.me.top_role)
        if revoke:
            if role in member.roles:
                await member.remove_roles(role, reason="Fim do acesso")
            status = "closed"
        else:
            if role not in member.roles:
                await member.add_roles(role, reason="Pedido confirmado")
                owned = True
            status = "active"
    except Exception as exc:
        logging.warning("cargo em revisão %s %s", item.id, type(exc).__name__)
    async with session.begin() as db:
        await db.execute(
            update(grants)
            .where(row(grants, item.id))
            .values(status=status, owned=owned or (item.owned and status == "review"))
        )
        await db.execute(log(None, "cargo:" + status, item.purchase))
    return True


async def run(bot):
    await bot.wait_until_ready()
    async with session.begin() as db:
        await db.execute(
            update(grants)
            .where(scope(grants), grants.c.status == "processing")
            .values(status="review")
        )
    while not bot.is_closed():
        try:
            guild = bot.get_guild(cfg.guild)
            if not guild or not await consume(guild):
                await asyncio.sleep(10)
        except Exception as exc:
            logging.warning("fila de cargos %s", type(exc).__name__)
            await asyncio.sleep(10)
