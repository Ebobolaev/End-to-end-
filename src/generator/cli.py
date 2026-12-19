"""Точка входа генератора интернет-магазина."""

from __future__ import annotations

import argparse
import logging
import random
import signal
from collections.abc import Sequence
from threading import Event

from generator.config import get_settings
from generator.generation.anomalies import AnomalyPolicy
from generator.generation.catalog import ShopCatalog
from generator.generation.orders import BatchGenerator
from generator.repository.clickhouse import ClickHouseRepository
from generator.repository.in_memory import InMemoryRepository
from generator.retry import RetryError, RetryPolicy, RetryStopped
from generator.service.generator import GeneratorService


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Генератор продаж интернет-магазина")
    parser.add_argument("--repository", choices=("in-memory", "clickhouse"), default="in-memory")
    parser.add_argument("--once", action="store_true", help="Записать один батч и завершить")
    args = parser.parse_args(argv)
    settings = get_settings()
    config = settings.generator
    logging.basicConfig(
        level=config.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    catalog = ShopCatalog(config.user_count, config.product_count, config.seed)
    policy = AnomalyPolicy(
        config.anomaly_probability, config.anomaly_strength, random.Random(config.seed)
    )
    generator = BatchGenerator(catalog.users, catalog.products, config.seed, policy)
    repository = (
        ClickHouseRepository(settings.clickhouse)
        if args.repository == "clickhouse"
        else InMemoryRepository()
    )
    stop = Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    retry = RetryPolicy(
        max_attempts=config.retry_max_attempts,
        base_delay=config.retry_base_delay_seconds,
        max_delay=config.retry_max_delay_seconds,
        backoff_factor=config.retry_backoff_factor,
        stop_event=stop,
    )
    service = GeneratorService(
        settings=config,
        batch_generator=generator,
        repository=repository,
        retry=retry,
        stop_event=stop,
    )
    try:
        if args.once:
            service.run_once()
        else:
            service.run()
    except RetryError as exc:
        logging.getLogger(__name__).error("%s: %s", exc, exc.__cause__)
        return 1
    except RetryStopped:
        return 0
    return 0
