"""Детерминированные справочники покупателей и товаров интернет-магазина."""

from __future__ import annotations

import random
from datetime import date, timedelta

from generator.models import Product, User

_CITIES = ["Москва", "Санкт-Петербург", "Казань", "Владивосток", "Екатеринбург", "Новосибирск"]
_SEGMENTS = ["new", "regular", "loyal", "premium"]
_CATEGORIES = {
    "Электроника": (800.0, 150000.0),
    "Одежда": (500.0, 25000.0),
    "Дом и кухня": (300.0, 50000.0),
    "Спорт": (400.0, 40000.0),
    "Книги": (150.0, 3000.0),
    "Красота": (200.0, 15000.0),
}
_NAMES = [
    "Александр",
    "Мария",
    "Дмитрий",
    "Анна",
    "Иван",
    "Елена",
    "Максим",
    "Ольга",
    "Артём",
    "Дарья",
]


class ShopCatalog:
    def __init__(self, user_count: int, product_count: int, seed: int) -> None:
        rng = random.Random(seed)
        start = date(2022, 1, 1)
        end = date(2026, 1, 1)
        span = (end - start).days
        self.users = [
            User(
                i,
                f"{rng.choice(_NAMES)}_{i:05d}",
                rng.choice(_CITIES),
                rng.choices(_SEGMENTS, weights=[35, 35, 22, 8])[0],
                start + timedelta(days=rng.randrange(span)),
            )
            for i in range(1, user_count + 1)
        ]
        categories = list(_CATEGORIES)
        self.products = []
        for i in range(1, product_count + 1):
            category = rng.choice(categories)
            low, high = _CATEGORIES[category]
            base_price = round(rng.uniform(low, high), 2)
            self.products.append(Product(i, category, base_price))
