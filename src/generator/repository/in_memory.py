"""In-memory адаптер для тестов и запуска без ClickHouse."""

from datetime import datetime

from generator.models import OrderLine, Product, User


class InMemoryRepository:
    def __init__(self) -> None:
        self.users: list[User] = []
        self.products: list[Product] = []
        self.order_lines: list[OrderLine] = []

    def ensure_schema(self) -> None:
        pass

    def insert_users(self, users: list[User]) -> None:
        self.users = list({u.user_id: u for u in [*self.users, *users]}.values())

    def insert_products(self, products: list[Product]) -> None:
        self.products = list({p.product_id: p for p in [*self.products, *products]}.values())

    def insert_order_lines(self, lines: list[OrderLine]) -> None:
        self.order_lines.extend(lines)

    def max_timestamp(self) -> datetime | None:
        return max((line.timestamp for line in self.order_lines), default=None)

    def max_order_id(self) -> int:
        return max((line.order_id for line in self.order_lines), default=0)
