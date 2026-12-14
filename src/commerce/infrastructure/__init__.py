import sqlalchemy as s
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
