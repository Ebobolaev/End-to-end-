"""Загрузка истории и пакетная запись потока продаж."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from threading import Event

from generator.config import GeneratorSettings
from generator.generation.orders import BatchGenerator
from generator.repository.base import Repository
from generator.retry import RetryPolicy, RetryStopped

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(UTC)


class GeneratorService:
    def __init__(
        self,
        *,
        settings: GeneratorSettings,
        batch_generator: BatchGenerator,
        repository: Repository,
        retry: RetryPolicy,
        stop_event: Event,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.settings = settings
        self.generator = batch_generator
        self.repository = repository
        self.retry = retry
        self.stop_event = stop_event
        self.clock = clock

    def _initialize(self) -> datetime | None:
        self.retry.execute(self.repository.ensure_schema)
        self.retry.execute(lambda: self.repository.insert_users(self.generator.users))
        self.retry.execute(lambda: self.repository.insert_products(self.generator.products))
        self.generator.set_next_order_id(self.retry.execute(self.repository.max_order_id) + 1)
        return self.retry.execute(self.repository.max_timestamp)

    def run_once(self) -> None:
        last = self._initialize()
        step = self.settings.backfill_step_seconds
        start = (
            last + timedelta(seconds=step) if last else self.settings.history_start(self.clock())
        )
        self._write_batch(start, step)

    def run(self) -> None:
        try:
            last = self._initialize()
            now = self.clock()
            step = self.settings.backfill_step_seconds
            start = self.settings.history_start(now)
            # При повторном запуске восстанавливаем только пропущенный диапазон.
            if last:
                start = max(start, last + timedelta(milliseconds=1))
            while start <= now and not self.stop_event.is_set():
                start = self._write_batch(start, step, through=now)

            logger.info("Historical data is ready; real-time generation started")
            start = max(now, last + timedelta(milliseconds=1)) if last else now
            while not self.stop_event.wait(self.settings.interval):
                end = self.clock()
                while start <= end and not self.stop_event.is_set():
                    start = self._write_batch(
                        start, self.settings.realtime_step_seconds, through=end
                    )
        except RetryStopped:
            pass
        finally:
            logger.info("Shop data generator stopped")

    def _write_batch(
        self,
        start: datetime,
        step: float,
        *,
        through: datetime | None = None,
    ) -> datetime:
        batch = self.generator.generate_sequence(
            start, self.settings.batch_size, step, through=through
        )
        if batch:
            self.retry.execute(lambda: self.repository.insert_order_lines(batch))
            logger.info("Batch inserted: %d fact rows", len(batch))
        assert self.generator.next_timestamp is not None
        return self.generator.next_timestamp
