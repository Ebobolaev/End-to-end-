#!/usr/bin/env bash
set -e

echo "==> [superset-init] Applying DB migrations..."
superset db upgrade

echo "==> [superset-init] Creating admin user (idempotent)..."
superset fab create-admin \
  --username "${SUPERSET_ADMIN_USERNAME}" \
  --firstname Admin \
  --lastname User \
  --email "${SUPERSET_ADMIN_EMAIL}" \
  --password "${SUPERSET_ADMIN_PASSWORD}" || true

echo "==> [superset-init] Running superset init..."
superset init

echo "==> [superset-init] Importing ClickHouse datasource..."
superset import-datasources -p /app/superset_home/clickhouse_datasource.yaml || true

echo "==> [superset-init] Setting real ClickHouse URI from env..."
superset set-database-uri \
  --database_name "ClickHouse Analytics" \
  --uri "clickhousedb+connect://${CLICKHOUSE_USER}:${CLICKHOUSE_PASSWORD}@${CLICKHOUSE_HOST}:${CLICKHOUSE_PORT}/${CLICKHOUSE_DB}" || true

echo "==> [superset-init] Done."