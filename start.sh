#!/bin/sh
# Точка входа контейнера api: миграции -> (опционально) администратор -> сервер
set -e
alembic upgrade head
python -m app.scripts.create_admin
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8081}" --proxy-headers --forwarded-allow-ips="*"
