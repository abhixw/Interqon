#!/bin/sh
set -e
# Apply schema migrations, then load or update curated content (idempotent), then serve.
# PORT is set by hosts such as Render; docker compose and local runs fall back to 8000.
alembic upgrade head
python -m app.seed
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*" --workers "${WEB_WORKERS:-2}"
