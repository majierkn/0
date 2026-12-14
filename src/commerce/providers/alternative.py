"""Checkout hospedado. Apenas Stripe de teste e PayPal sandbox."""

import re
from urllib.parse import urlsplit

from commerce.core import cfg
from commerce.domain import require
from commerce.providers import amount

PP = "https://api-m.sandbox.paypal.com/v2/checkout/orders"
ST = "https://api.stripe.com/v1/checkout/sessions"


def enabled(gateway):
    return {
        "stripe": cfg.stripe_key.startswith("sk_test_") and bool(cfg.stripe_account),
        "paypal": bool(cfg.paypal_id and cfg.paypal_secret and cfg.paypal_merchant),
        "pix": cfg.mp_token.startswith("TEST-") and bool(cfg.seller),
    }.get(gateway, False)


def safe_link(gateway, url):
    host = {"stripe": "checkout.stripe.com", "paypal": "www.sandbox.paypal.com"}[
        gateway
    ]
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.netloc == host)
    return url


async def pp_auth(client):
    res = await client.post(
        "https://api-m.sandbox.paypal.com/v1/oauth2/token",
        auth=(cfg.paypal_id, cfg.paypal_secret),
        data={"grant_type": "client_credentials"},
    )
    res.raise_for_status()
    return {"Authorization": "Bearer " + res.json()["access_token"]}


async def checkout(client, o):
    require(enabled(o.gateway))
    if o.remote:
        require(re.fullmatch("[a-zA-Z0-9_-]{1,200}", o.remote))
    back = cfg.origin + "/#compras"
    if o.gateway == "stripe":
        headers = {"Authorization": "Bearer " + cfg.stripe_key}
        account = await client.get("https://api.stripe.com/v1/account", headers=headers)
        account.raise_for_status()
        require(account.json()["id"] == cfg.stripe_account)
        if o.remote:
            res = await client.get(
                ST + "/" + o.remote,
                headers=headers,
                params={"expand[]": "payment_intent.latest_charge"},
            )
        else:
            headers["Idempotency-Key"] = o.id
            res = await client.post(
                ST,
                headers=headers,
                data={
                    "mode": "payment",
                    "success_url": back,
                    "cancel_url": back,
                    "client_reference_id": o.id,
                    "line_items[0][quantity]": "1",
                    "line_items[0][price_data][currency]": "brl",
                    "line_items[0][price_data][unit_amount]": str(o.amount),
                    "line_items[0][price_data][product_data][name]": "Compra digital",
                },
            )
    else:
        headers = await pp_auth(client)
        if o.remote:
            res = await client.get(PP + "/" + o.remote, headers=headers)
            res.raise_for_status()
            data = res.json()
            if data["status"] == "APPROVED" and o.state == "pending":
                pp_unit(o, data)
                headers["PayPal-Request-Id"] = o.id + "-cap"
                res = await client.post(
                    PP + "/" + o.remote + "/capture", headers=headers, json={}
                )
                res.raise_for_status()
                res = await client.get(PP + "/" + o.remote, headers=headers)
        else:
            headers["PayPal-Request-Id"] = o.id
            res = await client.post(
                PP,
                headers=headers,
                json={
                    "intent": "CAPTURE",
                    "purchase_units": [
                        {
                            "reference_id": o.id,
                            "amount": {"currency_code": "BRL", "value": amount(o)},
                        }
                    ],
                    "application_context": {"return_url": back, "cancel_url": back},
                },
            )
    res.raise_for_status()
    data = res.json()
    require(re.fullmatch("[a-zA-Z0-9_-]{1,200}", data["id"]))
    if o.gateway == "stripe":
        require(data["client_reference_id"] == o.id and data["livemode"] is False)
    return data


def pp_unit(o, data):
    require(data["id"] == o.remote and data["intent"] == "CAPTURE")
    (unit,) = data["purchase_units"]
    require(
        unit["reference_id"] == o.id
        and unit["payee"]["merchant_id"] == cfg.paypal_merchant
        and unit["amount"]["currency_code"] == "BRL"
        and unit["amount"]["value"] == amount(o)
    )
    return unit


def result(o, data):
    require(data["id"] == o.remote)
    if o.gateway == "stripe":
        require(
            data["livemode"] is False
            and data["client_reference_id"] == o.id
            and data["currency"] == "brl"
            and data["amount_total"] == o.amount
            and data["mode"] == "payment"
        )
        if data["payment_status"] == "paid":
            intent = data["payment_intent"]
            charge = intent["latest_charge"]
            require(
                data["status"] == "complete"
                and intent["status"] == "succeeded"
                and intent["amount_received"] == o.amount
                and intent["currency"] == "brl"
                and charge["paid"]
                and not charge["disputed"]
                and charge["amount_refunded"] == 0
            )
            return True, None, intent["id"]
        link = data.get("url")
    else:
        unit = pp_unit(o, data)
        if data["status"] == "COMPLETED":
            (capture,) = unit["payments"]["captures"]
            require(
                capture["status"] == "COMPLETED"
                and capture["amount"]["currency_code"] == "BRL"
                and capture["amount"]["value"] == amount(o)
                and not unit["payments"].get("refunds")
            )
            return True, None, capture["id"]
        link = next(
            (
                x["href"]
                for x in data["links"]
                if x["rel"] in ("approve", "payer-action")
            ),
            None,
        )
    return False, safe_link(o.gateway, link) if link else None, None
