import asyncio
from decimal import Decimal
from uuid import NAMESPACE_URL, UUID, uuid5

import discord
from discord import app_commands as ac
from discord.ext import commands
from sqlalchemy import select

from commerce.application import (
    balance,
    cart,
    category_create,
    create,
    edit_cart,
    enroll,
    refund,
    reserve,
    row,
    scope,
)
from commerce.core import cfg
from commerce.discord_app import roles
from commerce.domain import brl, require
from commerce.infrastructure import orders, products, refunds, session

guild = discord.Object(id=cfg.guild)


async def check(i):
    require(
        i.guild_id == cfg.guild
        and i.permissions.view_channel
        and i.app_permissions.view_channel
    )
    await i.response.defer(ephemeral=True, thinking=True)


async def link(i, title, anchor=""):
    view = discord.ui.View()
    view.add_item(
        discord.ui.Button(label="Abrir área privada", url=cfg.origin + "/" + anchor)
    )
    await i.followup.send(title, view=view, ephemeral=True)


class Storefront(discord.ui.LayoutView):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(
            discord.ui.TextDisplay(
                "## Loja digital\nConsulte o catálogo e acompanhe seus pedidos em privado."
            )
        )
        button = discord.ui.Button(
            label="Abrir loja",
            custom_id="orla:open:1",
            style=discord.ButtonStyle.primary,
        )
        button.callback = self.open
        self.add_item(discord.ui.ActionRow(button))

    async def open(self, i):
        if i.guild_id != cfg.guild or not i.permissions.view_channel:
            return
        await check(i)
        await link(i, "Escolha seu produto", "#catalogo")


class Store(commands.Cog):
    loja = ac.Group(name="loja", description="Vitrine")
    produto = ac.Group(name="produto", description="Catálogo")
    pedido = ac.Group(name="pedido", description="Minhas reservas")
    reembolso = ac.Group(name="reembolso", description="Pós-venda")
    config = ac.Group(name="config", description="Configuração")

    categoria = ac.Group(name="categoria", description="Categorias")

    @categoria.command(name="criar")
    async def criar_categoria(self, i: discord.Interaction, nome: str):
        await check(i)
        await category_create(i.user.id, nome)
        await i.followup.send("Categoria criada", ephemeral=True)

    carrinho = ac.Group(name="carrinho", description="Revisar produtos")
    afiliado = ac.Group(name="afiliado", description="Indicações")
    cashback = ac.Group(name="cashback", description="Créditos disponíveis")
    privacidade = ac.Group(name="privacidade", description="Dados pessoais")
    assinatura = ac.Group(name="assinatura", description="Planos de cargo")

    @carrinho.command(name="ver")
    async def basket(self, i: discord.Interaction):
        await check(i)
        async with session.begin() as db:
            basket = await cart(db, i.user.id)
        await link(
            i,
            (
                "\n".join(
                    f"{item['qty']} × {discord.utils.escape_markdown(item['name'])}"
                    for item in basket.items.values()
                )[:1750]
                if basket and basket.items
                else "Carrinho vazio"
            ),
            "#carrinho",
        )

    @carrinho.command(name="alterar")
    async def adjust(self, i: discord.Interaction, produto: str, quantidade: int):
        await check(i)
        async with session.begin() as db:
            basket = await cart(db, i.user.id)
        await edit_cart(
            i.user.id,
            str(UUID(produto)),
            quantidade,
            basket.version if basket else None,
        )
        await link(i, "Carrinho atualizado", "#carrinho")

    @afiliado.command(name="codigo")
    async def code(self, i: discord.Interaction):
        await check(i)
        await link(i, "Seu código · " + await enroll(i.user.id), "#perfil")

    @cashback.command(name="saldo")
    async def credit(self, i: discord.Interaction):
        await check(i)
        async with session.begin() as db:
            total = await balance(db, i.user.id)
        await link(i, "Saldo · " + brl(total), "#perfil")

    @privacidade.command(name="consultar")
    async def profile(self, i: discord.Interaction):
        await check(i)
        await link(i, "Exportação e solicitações de privacidade", "#perfil")

    @assinatura.command(name="planos")
    async def plans(self, i: discord.Interaction):
        await check(i)
        await link(i, "Consulte seus períodos de acesso", "#perfil")

    @config.command()
    async def iniciar(self, i: discord.Interaction):
        await check(i)
        require(i.user.id == cfg.manager)
        await link(i, "Gerencie produtos, estoque e cupons")

    @produto.command()
    async def criar(
        self, i: discord.Interaction, nome: str, preco: str, categoria: str = "Geral"
    ):
        await check(i)
        value = Decimal(preco.replace(",", ".")) * 100
        require(value == int(value))
        key = await create(i.user.id, nome, int(value), categoria)
        await link(i, f"Produto {key} criado. Importe licenças no painel.")

    @produto.command(name="plano")
    async def plano(
        self,
        i: discord.Interaction,
        nome: str,
        centavos: int,
        cargo: discord.Role,
        dias: int,
    ):
        await check(i)
        require(i.user.id == cfg.manager)
        roles.safe_role(i.guild, cargo)
        key = await create(
            i.user.id,
            nome,
            centavos,
            "Planos",
            kind="role",
            role_id=cargo.id,
            days=dias,
        )
        await link(i, f"Plano {key} cadastrado")

    @loja.command()
    async def publicar(self, i: discord.Interaction):
        await check(i)
        require(i.user.id == cfg.manager and i.app_permissions.send_messages)
        await i.channel.send(view=Storefront())
        await i.followup.send("Vitrine publicada", ephemeral=True)

    @loja.command()
    async def abrir(self, i: discord.Interaction):
        await check(i)
        async with session.begin() as db:
            items = (
                await db.execute(
                    select(products).where(scope(products), products.c.active).limit(10)
                )
            ).all()
        await link(
            i,
            "\n".join(
                f"{discord.utils.escape_markdown(p.name)} · {brl(p.price)} · `{p.id}`"
                for p in items
            )[:1900]
            or "Catálogo vazio",
            "#catalogo",
        )

    @ac.command()
    async def checkout(
        self,
        i: discord.Interaction,
        produto: str | None = None,
        centavos: int = 0,
        quantidade: int = 1,
        cupom: str | None = None,
    ):
        await check(i)
        title = "Confira suas reservas"
        if produto:
            o = await reserve(
                i.user.id,
                str(UUID(produto)),
                quantidade,
                centavos,
                cupom,
                str(uuid5(NAMESPACE_URL, str(i.id))),
            )
            title = f"Reserva {o.id} · {brl(o.amount)}. Revise antes de pagar."
        await link(i, title, "#compras")

    @pedido.command()
    async def consultar(self, i: discord.Interaction, pedido: str):
        await check(i)
        async with session.begin() as db:
            o = (
                await db.execute(
                    select(orders).where(
                        row(orders, str(UUID(pedido))), orders.c.buyer == i.user.id
                    )
                )
            ).first()
            require(o)
            await link(i, f"{brl(o.amount)} · {o.state}", "#compras")

    @ac.command()
    async def compras(self, i: discord.Interaction):
        await check(i)
        await link(i, "Consulte e resgate suas licenças", "#compras")

    @reembolso.command()
    async def solicitar(self, i: discord.Interaction, pedido: str, motivo: str):
        await check(i)
        await refund(i.user.id, str(UUID(pedido)), motivo)
        await link(i, "Solicitação registrada")

    @reembolso.command(name="listar")
    async def listar_reembolsos(self, i: discord.Interaction):
        await check(i)
        require(i.user.id == cfg.finance)
        async with session.begin() as db:
            items = (
                await db.execute(
                    select(refunds)
                    .where(scope(refunds), refunds.c.status == "requested")
                    .limit(10)
                )
            ).all()
        await link(
            i,
            "\n".join(
                f"Pedido {r.purchase} · solicitação {r.id} · {brl(r.amount)}"
                for r in items
            )
            or "Sem solicitações",
        )

    @reembolso.command()
    async def aprovar(
        self, i: discord.Interaction, pedido: str, solicitacao: str, confirmar: bool
    ):
        await check(i)
        require(confirmar)
        await refund(i.user.id, str(UUID(pedido)), request_id=str(UUID(solicitacao)))
        await link(i, "Aprovado internamente. Estorno externo pendente.")


class Bot(commands.Bot):
    def __init__(self, sync=False):
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents(guilds=True),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.sync_requested = sync

    async def setup_hook(self):
        await self.add_cog(Store(), guild=guild)
        self.add_view(Storefront())
        self.tree.on_error = self.failure
        if self.sync_requested and self.tree.get_commands(guild=guild):
            await self.tree.sync(guild=guild)

    async def failure(self, i, error):
        send = i.followup.send if i.response.is_done() else i.response.send_message
        await send(
            "Verifique os dados e as permissões. Consulte /compras antes de repetir.",
            ephemeral=True,
        )


async def run(sync=False):
    require(
        cfg.bot_token and cfg.origin.startswith("https://"), "Configure o bot e HTTPS"
    )
    async with Bot(sync) as bot:
        if sync:
            await bot.login(cfg.bot_token)
        else:
            task = asyncio.create_task(roles.run(bot))
            try:
                await bot.start(cfg.bot_token)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
