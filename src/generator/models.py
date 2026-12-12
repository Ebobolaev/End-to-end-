"""Домен интернет-магазина: справочники покупателей/товаров и строки заказов."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True)
class User:
    user_id: int
    name: str
    city: str
    segment: str
    registration_date: date


@dataclass(frozen=True, slots=True)
class Product:
    product_id: int
    category: str
    base_price: float


@dataclass(frozen=True, slots=True)
class OrderLine:
    """Одна строка заказа. price — цена единицы до скидки; discount — процент 0..100."""

    order_id: int
    line_number: int
    timestamp: datetime
    user_id: int
    product_id: int
    quantity: int
    price: float
    discount: float
