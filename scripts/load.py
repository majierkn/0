"""Medição sintética em banco de teste isolado, sem chamadas externas."""

import asyncio
import time
from uuid import uuid4

from commerce.application import create, load, reserve
from commerce.core import cfg
from commerce.infrastructure import engine


async def main():
    cfg.guild = uuid4().int >> 68
    p = await create(cfg.manager, "Carga", 1990)
    await load(cfg.manager, p, [str(uuid4()) for _ in range(100)])
    gate = asyncio.Semaphore(10)

    async def buy(i):
        async with gate:
            start = time.perf_counter()
            await reserve(100 + i, p, 1, 1990, None, str(uuid4()))
            return 1000 * (time.perf_counter() - start)

    start = time.perf_counter()
    times = sorted(await asyncio.gather(*(buy(i) for i in range(100))))
    print(
        f"100 reservas, 10 concorrentes, 0 erros, {100/(time.perf_counter()-start):.1f}/s, p50 {times[49]:.1f} ms, p95 {times[94]:.1f} ms, p99 {times[98]:.1f} ms"
    )
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
