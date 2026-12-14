class Conflict(Exception):
    pass


def require(ok: object, message: str = "Operação indisponível") -> None:
    if not ok:
        raise Conflict(message)


def split(total: int, n: int) -> list[int]:
    require(n > 0 and total >= 0)
    q, r = divmod(total, n)
    return [q + int(i < r) for i in range(n)]


def quote(price: int, n: int, percent: int = 0, credit: int = 0) -> tuple[int, int]:
    require(0 < price <= 10000000 and 1 <= n <= 50 and 0 <= percent < 100)
    gross = price * n
    net = gross - (gross * percent + 50) // 100
    require(0 <= credit <= net)
    return net - credit, credit


def brl(amount: int) -> str:
    return f"R$ {amount//100},{amount%100:02d}"
