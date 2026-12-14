import argparse
import asyncio

import uvicorn

from commerce import discord_app, workers
from commerce.core import cfg
from commerce.providers.alternative import enabled
from commerce.web import health


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=["api", "bot", "sync", "worker", "doctor", "all"]
    )
    mode = parser.parse_args().mode
    await health()
    if mode == "doctor":
        print(
            "Stripe teste:",
            enabled("stripe"),
            "PayPal sandbox:",
            enabled("paypal"),
            "Envio de estornos:",
            cfg.refund_enabled,
            "Banco acessível. Bot:",
            bool(cfg.bot_token),
            "OAuth:",
            bool(cfg.client_id and cfg.client_secret),
            "Pix teste:",
            bool(
                cfg.mp_token.startswith("TEST-")
                and cfg.mp_secret
                and cfg.account
                and cfg.seller
            ),
        )
        return
    if mode == "sync":
        return await discord_app.run(True)
    api = uvicorn.Server(
        uvicorn.Config("commerce.web:app", host="0.0.0.0", port=8000, access_log=False)
    )
    jobs = {"api": api.serve, "bot": discord_app.run, "worker": workers.run}
    if mode != "all":
        return await jobs[mode]()
    done, pending = await asyncio.wait(
        [asyncio.create_task(job()) for job in jobs.values()],
        return_when=asyncio.FIRST_COMPLETED,
    )
    for task in pending:
        task.cancel()
    for task in done:
        task.result()


if __name__ == "__main__":
    asyncio.run(main())
