"""Генерация заказов с суточным профилем, трендом и редкими выбросами."""

from __future__ import annotations

import random
from bisect import bisect_right
from datetime import datetime, time, timedelta
from itertools import accumulate

from generator.models import OrderLine, Product, User

from .anomalies import AnomalyKind, AnomalyPolicy
from .seasonality import order_activity_factor

SEGMENT_WEIGHTS = {"new": 0.7, "regular": 1.0, "loyal": 1.4, "premium": 1.8}


class BatchGenerator:
    def __init__(
        self,
        users: list[User],
        products: list[Product],
        seed: int,
        anomaly_policy: AnomalyPolicy,
    ) -> None:
        self.users = users
        self.products = products
        self.rng = random.Random(seed + 991)
        self.policy = anomaly_policy
        self._eligible_users = sorted(users, key=lambda user: user.registration_date)
        self._registration_dates = [user.registration_date for user in self._eligible_users]
        self._user_weights = list(
            accumulate(SEGMENT_WEIGHTS[user.segment] for user in self._eligible_users)
        )
        self._next_order_id = 1
        self.next_timestamp: datetime | None = None

    def set_next_order_id(self, value: int) -> None:
        self._next_order_id = max(1, value)

    def generate_sequence(
        self,
        start: datetime,
        count: int,
        step_seconds: float,
        *,
        through: datetime | None = None,
    ) -> list[OrderLine]:
        lines: list[OrderLine] = []
        at = max(
            start,
            datetime.combine(
                self._registration_dates[0],
                time.min,
                tzinfo=start.tzinfo,
            ),
        )
        while len(lines) < count and (through is None or at <= through):
            user = self._choose_user(at)
            activity = order_activity_factor(at)
            line_count = self.rng.choices([1, 2, 3, 4], weights=[55, 27, 13, 5])[0]
            line_count = min(line_count, count - len(lines))
            for line_number in range(1, line_count + 1):
                lines.append(self._make_line(line_number, at, user))
            self._next_order_id += 1
            at += timedelta(seconds=step_seconds * self.rng.uniform(0.65, 1.35) / activity)
        self.next_timestamp = at
        return lines

    def _choose_user(self, at: datetime) -> User:
        eligible_count = bisect_right(self._registration_dates, at.date())
        draw = self.rng.random() * self._user_weights[eligible_count - 1]
        return self._eligible_users[bisect_right(self._user_weights, draw, hi=eligible_count)]

    def _make_line(self, line_number: int, at: datetime, user: User) -> OrderLine:
        product = self.rng.choice(self.products)
        quantity = self.rng.choices([1, 2, 3, 4, 5], weights=[58, 23, 11, 5, 3])[0]
        price = product.base_price * self.rng.uniform(0.92, 1.08)
        discount = self.rng.choices([0, 5, 10, 15, 20, 30], weights=[40, 10, 20, 15, 12, 3])[0]
        anomaly = self.policy.decide()
        if anomaly == AnomalyKind.QUANTITY_SPIKE:
            quantity = max(50, round(self.rng.randint(50, 100) * self.policy.strength / 3))
        elif anomaly == AnomalyKind.PRICE_SPIKE:
            price *= max(5, self.rng.uniform(5, 10) * self.policy.strength / 3)
        return OrderLine(
            self._next_order_id,
            line_number,
            at,
            user.user_id,
            product.product_id,
            quantity,
            round(price, 2),
            float(discount),
        )
