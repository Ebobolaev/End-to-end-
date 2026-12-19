"""Сезонность заказов: суточный пик и долгосрочный тренд."""

from __future__ import annotations

import math
from datetime import datetime


def order_activity_factor(at: datetime) -> float:
    hour = at.hour + at.minute / 60
    daily = 0.65 + 0.55 * (1 + math.cos(2 * math.pi * (hour - 19) / 24)) / 2
    day = at.timetuple().tm_yday
    annual = 0.9 + 0.2 * (1 + math.cos(2 * math.pi * (day - 350) / 365.25)) / 2
    elapsed = max(0.0, (at.date() - datetime(2025, 1, 1).date()).days)
    trend = min(1.6, 1.0 + elapsed * 0.00025)
    return daily * annual * trend
