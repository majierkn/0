import re
from decimal import Decimal

from commerce.core import cfg
from commerce.domain import require
from commerce.providers import amount, request, validate
from commerce.providers.alternative import enabled, pp_auth


async def process(client, o, r, before, previous):
    """Confirma somente após GET. Em resultado incerto mantém o mesmo ID lógico."""
    require(cfg.refund_enabled and enabled(o.gateway))
    require(re.fullmatch("[a-zA-Z0-9_-]{1,200}", o.remote))
    if o.gateway == "pix":
        data = await request(client, o)
        require(
            data["id"] == o.remote
            and data["external_reference"] == o.id
            and data["live_mode"] is False
            and str(data["user_id"]) == cfg.seller
            and data["currency"] == "BRL"
            and data["total_amount"] == amount(o)
        )
        (p,) = data["transactions"]["payments"]
        require(
            p["amount"] == amount(o)
            and p["payment_method"]["id"] == "pix"
            and p["payment_method"]["type"] == "bank_transfer"
        )
        if o.payment_id:
            require(p["id"] == o.payment_id)
        total = Decimal(str(p.get("refunded_amount", 0))) * 100
        if total == before + r.amount and data["status"] in (
            "refunded",
            "partially_refunded",
            "processed",
        ):
            matches = [
                x
                for x in data["transactions"]["refunds"]
                if x["status"] == "processed"
                and x["amount"] == amount(r)
                and x["id"] not in previous
            ]
            require(len(matches) == 1)
            return matches[0]["id"], True
        require(total == before)
        if before:
            require(
                data["status"] in ("partially_refunded", "processed")
                and all(x["id"] in previous for x in data["transactions"]["refunds"])
            )
        if not before:
            require(validate(o, data)[0])
        if r.status == "sent":
            return None, False
        payload = (
            {}
            if r.amount == o.amount
            else {"json": {"transactions": [{"id": p["id"], "amount": amount(r)}]}}
        )
        res = await client.post(
            "https://api.mercadopago.com/v1/orders/" + o.remote + "/refund",
            headers={
                "Authorization": "Bearer " + cfg.mp_token,
                "X-Idempotency-Key": r.id,
            },
            **payload,
        )
        res.raise_for_status()
        return None, False
    require(o.payment_id and re.fullmatch("[a-zA-Z0-9_-]{1,200}", o.payment_id))
    if r.remote:
        require(re.fullmatch("[a-zA-Z0-9_-]{1,200}", r.remote))
    if o.gateway == "stripe":
        url = "https://api.stripe.com/v1/refunds"
        headers = {"Authorization": "Bearer " + cfg.stripe_key}
        account = await client.get("https://api.stripe.com/v1/account", headers=headers)
        account.raise_for_status()
        require(account.json()["id"] == cfg.stripe_account)
        if not r.remote:
            headers["Idempotency-Key"] = r.id
            res = await client.post(
                url,
                headers=headers,
                data={
                    "payment_intent": o.payment_id,
                    "amount": str(r.amount),
                    "metadata[reference]": r.id,
                },
            )
        else:
            res = await client.get(url + "/" + r.remote, headers=headers)
        res.raise_for_status()
        d = res.json()
        require(
            d["payment_intent"] == o.payment_id
            and d["amount"] == r.amount
            and d["currency"] == "brl"
            and d["metadata"]["reference"] == r.id
            and d["status"] in ("succeeded", "pending")
        )
        confirmed = d["status"] == "succeeded"
    else:
        headers = await pp_auth(client)
        base = "https://api-m.sandbox.paypal.com/v2/payments/"
        if not r.remote:
            headers["PayPal-Request-Id"] = r.id
            res = await client.post(
                base + "captures/" + o.payment_id + "/refund",
                headers=headers,
                json={
                    "amount": {"currency_code": "BRL", "value": amount(r)},
                    "invoice_id": r.id,
                },
            )
        else:
            res = await client.get(base + "refunds/" + r.remote, headers=headers)
        res.raise_for_status()
        d = res.json()
        require(
            d["invoice_id"] == r.id
            and d["amount"]["currency_code"] == "BRL"
            and d["amount"]["value"] == amount(r)
            and d["status"] in ("PENDING", "COMPLETED")
            and any(
                x["rel"] == "up" and x["href"] == base + "captures/" + o.payment_id
                for x in d["links"]
            )
        )
        confirmed = d["status"] == "COMPLETED"
    require(not r.remote or d["id"] == r.remote)
    return d["id"], bool(r.remote and confirmed)
