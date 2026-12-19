"""Подключение к ClickHouse и пакетная запись данных магазина."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from importlib.resources import files
from typing import Any

import clickhouse_connect
from clickhouse_connect.driver.client import Client

from generator.config import ClickHouseSettings
from generator.models import OrderLine, Product, User

FACT_COLUMNS = (
    "order_id",
    "line_number",
    "timestamp",
    "user_id",
    "product_id",
    "quantity",
    "price",
    "discount",
)


def money(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


class ClickHouseRepository:
    def __init__(self, settings: ClickHouseSettings) -> None:
        self.settings = settings
        self._client: Client | None = None

    def _conn(self) -> Client:
        if self._client is None:
            self._client = clickhouse_connect.get_client(
                host=self.settings.host,
                port=self.settings.port,
                username=self.settings.user,
                password=self.settings.password,
                database=self.settings.database,
                connect_timeout=3,
                send_receive_timeout=10,
                query_retries=0,
            )
        return self._client

    def ensure_schema(self) -> None:
        client = self._conn()
        schema = files(__package__).joinpath("shop_schema.sql").read_text(encoding="utf-8")
        for statement in schema.split(";"):
            if statement.strip():
                client.command(statement)
        # На существующем томе CREATE TABLE IF NOT EXISTS оставляет старые настройки.
        client.command(
            "ALTER TABLE fact_orders MODIFY SETTING non_replicated_deduplication_window = 256"
        )

    def _insert_new_dimension_rows(
        self,
        table: str,
        rows: Sequence[tuple[Any, ...]],
        columns: Sequence[str],
    ) -> None:
        client = self._conn()
        primary_key = columns[0]
        existing_ids = {
            row[0] for row in client.query(f"SELECT {primary_key} FROM {table}").result_rows
        }
        missing = [row for row in rows if row[0] not in existing_ids]
        if missing:
            client.insert(table, missing, column_names=columns)

    def insert_users(self, users: list[User]) -> None:
        self._insert_new_dimension_rows(
            "dim_users",
            [(u.user_id, u.name, u.city, u.segment, u.registration_date) for u in users],
            ("user_id", "name", "city", "segment", "registration_date"),
        )

    def insert_products(self, products: list[Product]) -> None:
        self._insert_new_dimension_rows(
            "dim_products",
            [(p.product_id, p.category, money(p.base_price)) for p in products],
            ("product_id", "category", "base_price"),
        )

    def insert_order_lines(self, lines: list[OrderLine]) -> None:
        if lines:
            rows = [
                (
                    x.order_id,
                    x.line_number,
                    x.timestamp,
                    x.user_id,
                    x.product_id,
                    x.quantity,
                    money(x.price),
                    money(x.discount),
                )
                for x in lines
            ]
            batch_ids = ",".join(f"{line.order_id}:{line.line_number}" for line in lines)
            token = sha256(batch_ids.encode()).hexdigest()
            self._conn().insert(
                "fact_orders",
                rows,
                column_names=FACT_COLUMNS,
                settings={
                    "insert_deduplication_token": token,
                    "deduplicate_blocks_in_dependent_materialized_views": 1,
                },
            )

    def max_timestamp(self) -> datetime | None:
        rows = self._conn().query("SELECT maxOrNull(timestamp) FROM fact_orders").result_rows
        return rows[0][0]

    def max_order_id(self) -> int:
        rows = self._conn().query("SELECT max(order_id) FROM fact_orders").result_rows
        return int(rows[0][0])
