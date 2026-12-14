import sqlalchemy as s
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from commerce.core import cfg

engine = create_async_engine(cfg.database_url, hide_parameters=True, pool_pre_ping=True)
session = async_sessionmaker(engine)
meta = s.MetaData()
C = s.Column
T = s.Text
Int = s.Integer
U = s.Uuid(as_uuid=False)
D = s.DateTime(timezone=True)


def table(name, *cols):
    return s.Table(
        name,
        meta,
        C("guild", s.BigInteger, primary_key=True),
        C("id", U, primary_key=True, server_default=s.text("gen_random_uuid()")),
        C("created", D, nullable=False, server_default=s.func.now()),
        *cols,
    )


def ref(name, target):
    return s.ForeignKeyConstraint(["guild", name], [target + ".guild", target + ".id"])


products = table(
    "products",
    C("name", T, nullable=False),
    C("category", T),
    C("price", Int, nullable=False),
    s.CheckConstraint("price>0"),
    C("active", s.Boolean, server_default=s.true(), nullable=False),
)
coupons = table(
    "coupons",
    C("code", T, nullable=False),
    C("percent", Int, nullable=False),
    C("remaining", Int, nullable=False),
    s.UniqueConstraint("guild", "code"),
    s.CheckConstraint("percent between 1 and 99 and remaining>=0"),
)
orders = table(
    "orders",
    C("buyer", s.BigInteger, nullable=False),
    C("product", U, nullable=False),
    ref("product", "products"),
    C("qty", Int, nullable=False),
    C("amount", Int, nullable=False),
    C("price", Int, nullable=False),
    C("coupon", T),
    C("state", T, nullable=False),
    C("expires", D, nullable=False),
    C("remote", T, unique=True),
    C("email", T),
    C("qr", T),
    C("next_run", D, server_default=s.func.now()),
    C("attempts", Int, server_default="0"),
    s.CheckConstraint("qty>0 and amount>0"),
    s.Index("queue", "guild", "next_run"),
)
stock = table(
    "stock",
    C("product", U, nullable=False),
    ref("product", "products"),
    C("secret", T, nullable=False),
    C("digest", T, nullable=False),
    s.UniqueConstraint("guild", "digest"),
    C("purchase", U),
    ref("purchase", "orders"),
    s.Index("available", "guild", "product", "purchase"),
)
ledger = table(
    "ledger",
    C("purchase", U, nullable=False),
    ref("purchase", "orders"),
    C("effect", T, nullable=False),
    C("amount", Int, nullable=False),
    s.UniqueConstraint("guild", "purchase", "effect"),
)
audit = table(
    "audit", C("actor", s.BigInteger), C("action", T, nullable=False), C("target", U)
)
inbox = table(
    "inbox",
    C("remote", T, nullable=False),
    C("request", T, nullable=False),
    s.UniqueConstraint("guild", "request"),
    C("handled", s.Boolean, server_default=s.false()),
)
sessions = table("sessions", C("actor", s.BigInteger), C("expires", D, nullable=False))
tickets = table(
    "tickets",
    C("buyer", s.BigInteger, nullable=False),
    C("purchase", U, nullable=False),
    ref("purchase", "orders"),
    C("reason", T, nullable=False),
    C("answer", T),
)

categories = table(
    "categories", C("name", T, nullable=False), s.UniqueConstraint("guild", "name")
)


orders.append_column(C("lines", JSONB))
orders.append_column(C("credit", Int, nullable=False, server_default="0"))
orders.append_column(C("referral", T))
orders.append_column(C("gateway", T, nullable=False, server_default="pix"))
orders.append_column(C("payment_id", T))
carts = table(
    "carts",
    C("buyer", s.BigInteger, nullable=False),
    C("items", JSONB, nullable=False),
    C("version", U, nullable=False),
    C("expires", D, nullable=False),
    s.UniqueConstraint("guild", "buyer"),
)
refunds = table(
    "refunds",
    C("purchase", U, nullable=False),
    ref("purchase", "orders"),
    C("amount", Int, nullable=False),
    C("status", T, nullable=False),
    C("previous", T, nullable=False),
    C("reason", T, nullable=False),
    C("remote", T),
    s.CheckConstraint("amount>0"),
    s.UniqueConstraint("guild", "remote"),
)
rewards = table(
    "rewards",
    C("buyer", s.BigInteger, nullable=False),
    C("purchase", U, nullable=False),
    ref("purchase", "orders"),
    C("kind", T, nullable=False),
    C("amount", Int, nullable=False),
    C("available", D, nullable=False),
    s.UniqueConstraint("guild", "purchase", "kind"),
)
partners = table(
    "partners",
    C("buyer", s.BigInteger, nullable=False),
    C("code", T, nullable=False),
    s.UniqueConstraint("guild", "code"),
    s.UniqueConstraint("guild", "buyer"),
)
privacy = table(
    "privacy",
    C("buyer", s.BigInteger, nullable=False),
    C("kind", T, nullable=False),
    C("status", T, nullable=False, server_default="open"),
)

products.append_column(C("kind", T, nullable=False, server_default="license"))
products.append_column(C("role_id", s.BigInteger))
products.append_column(C("days", Int, nullable=False, server_default="0"))
products.append_column(C("asset", T))
grants = table(
    "grants",
    C("purchase", U, nullable=False),
    ref("purchase", "orders"),
    C("product", U, nullable=False),
    ref("product", "products"),
    C("buyer", s.BigInteger, nullable=False),
    C("role_id", s.BigInteger, nullable=False),
    C("expires", D),
    C("status", T, nullable=False),
    C("owned", s.Boolean, nullable=False, server_default=s.false()),
    s.UniqueConstraint("guild", "purchase", "product"),
)

payouts = table(
    "payouts",
    C("buyer", s.BigInteger, nullable=False),
    C("amount", Int, nullable=False),
    C("status", T, nullable=False),
    C("proof", T),
    s.CheckConstraint("amount>0"),
)
