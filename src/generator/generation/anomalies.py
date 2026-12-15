"""Политика выбросов в фактах продаж (без дополнительного флага в схеме)."""

from __future__ import annotations

import random
from enum import StrEnum


class AnomalyKind(StrEnum):
    QUANTITY_SPIKE = "quantity_spike"
    PRICE_SPIKE = "price_spike"


class AnomalyPolicy:
    def __init__(self, probability: float, strength: float, rng: random.Random) -> None:
        self.probability = probability
        self.strength = strength
        self.rng = rng

    def decide(self) -> AnomalyKind | None:
        if self.rng.random() >= self.probability:
            return None
        return self.rng.choice(list(AnomalyKind))
