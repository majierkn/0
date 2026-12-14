"""Inicialização local sem sobrescrever configuração."""

import os
import secrets
from pathlib import Path

from cryptography.fernet import Fernet

settings = (
    Path(".env.example")
    .read_text()
    .replace("KEY=\n", "KEY=" + Fernet.generate_key().decode() + "\n")
    .replace(
        "POSTGRES_PASSWORD=\n", "POSTGRES_PASSWORD=" + secrets.token_hex(24) + "\n"
    )
)
with os.fdopen(os.open(".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
    f.write(settings)
