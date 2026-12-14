#!/bin/bash
set -euo pipefail
python -m compileall -q src tests scripts main.py
python -m pip check
ruff check .
black --check .
mypy src/commerce/domain src/commerce/providers
alembic upgrade head
alembic check
python -m commerce doctor
pytest -q
docker compose config -q
