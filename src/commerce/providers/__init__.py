import hmac
import re
import time
from decimal import Decimal

from commerce.application import decrypt
from commerce.core import cfg
from commerce.domain import require


def signed(resource: str, request: str, header: str, secret: str) -> bool:
    if (
        not secret
        or not re.fullmatch("[A-Za-z0-9]{1,100}", resource)
        or not re.fullmatch("[A-Za-z0-9-]{1,128}", request)
    ):
        return False
    parts = dict(x.strip().split("=", 1) for x in header.split(",") if "=" in x)
    ts = parts.get("ts", "")
    if not re.fullmatch("[0-9]{10}([0-9]{3})?", ts):
        return False
    if abs(time.time() - int(ts) / (1000 if len(ts) == 13 else 1)) > 300:
        return False
    payload = f"id:{resource.lower()};request-id:{request};ts:{ts};"
    return header.isascii() and hmac.compare_digest(
        hmac.digest(secret.encode(), payload.encode(), "sha256").hex(),
        parts.get("v1", ""),
    )


def amount(o):
    return f"{o.amount//100}.{o.amount%100:02d}"


def validate(o, data):
    require(
        data["id"] == o.remote
        and data["external_reference"] == o.id
        and data["live_mode"] is False
    )
    require(
        str(data["user_id"]) == cfg.seller
        and data["currency"] == "BRL"
        and data["total_amount"] == amount(o)
    )
    (p,) = data["transactions"]["payments"]
    m = p["payment_method"]
    require(
        m["id"] == "pix" and m["type"] == "bank_transfer" and p["amount"] == amount(o)
    )
    if all(
        x["status"] == "processed" and x["status_detail"] == "accredited"
        for x in (data, p)
    ):
        require(
            data["total_paid_amount"] == amount(o)
            and not data["transactions"].get("refunds")
            and not Decimal(str(p.get("refunded_amount", 0)))
        )
        return True, None
    require(data["status"] in ("created", "processing", "action_required"))
    return False, m.get("qr_code")


async def request(client, o):
    require(cfg.mp_token.startswith("TEST-") and cfg.seller)
    url = "https://api.mercadopago.com/v1/orders"
    headers = {"Authorization": "Bearer " + cfg.mp_token}
    if not o.remote:
        headers["X-Idempotency-Key"] = o.id
        body = {
            "type": "online",
            "processing_mode": "automatic",
            "total_amount": amount(o),
            "external_reference": o.id,
            "payer": {"email": decrypt(o.email)},
            "transactions": {
                "payments": [
                    {
                        "amount": amount(o),
                        "payment_method": {"id": "pix", "type": "bank_transfer"},
                        "expiration_time": "PT30M",
                    }
                ]
            },
        }
        response = await client.post(url, headers=headers, json=body)
    else:
        require(re.fullmatch("[A-Za-z0-9]{1,100}", o.remote))
        response = await client.get(url + "/" + o.remote, headers=headers)
    response.raise_for_status()
    return response.json()
