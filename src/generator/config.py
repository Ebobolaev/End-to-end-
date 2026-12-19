"""Конфигурация интернет-магазина: GENERATOR_* и CLICKHOUSE_*."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ClickHouseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CLICKHOUSE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )
    host: str = "localhost"
    port: int = Field(default=8123, ge=1, le=65535)
    database: str = Field(
        default="analytics",
        validation_alias=AliasChoices("CLICKHOUSE_DB", "CLICKHOUSE_DATABASE"),
    )
    user: str = "default"
    password: str = ""


class GeneratorSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GENERATOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )
    batch_size: int = Field(default=1000, ge=1)
    interval: float = Field(default=2.0, gt=0)
    history_days: int = Field(default=7, ge=0)
    backfill_start: datetime | None = None
    backfill_step_seconds: float = Field(default=60.0, ge=0.1)
    realtime_step_seconds: float = Field(default=1.0, ge=0.1)
    seed: int = 42
    anomaly_probability: float = Field(
        default=0.01,
        ge=0,
        le=1,
        validation_alias=AliasChoices("GENERATOR_ANOMALY_RATE", "GENERATOR_ANOMALY_PROBABILITY"),
    )
    anomaly_strength: float = Field(default=3.0, ge=0.0, le=30.0)
    user_count: int = Field(default=1000, ge=1)
    product_count: int = Field(default=300, ge=1)
    log_level: str = "INFO"
    retry_max_attempts: int = Field(default=5, ge=1)
    retry_base_delay_seconds: float = Field(default=0.5, ge=0.0)
    retry_max_delay_seconds: float = Field(default=30.0, ge=0.0)
    retry_backoff_factor: float = Field(default=2.0, ge=1.0)

    def history_start(self, now: datetime) -> datetime:
        start = self.backfill_start or now - timedelta(days=self.history_days)
        return start.replace(tzinfo=UTC) if start.tzinfo is None else start.astimezone(UTC)


@dataclass(frozen=True, slots=True)
class Settings:
    generator: GeneratorSettings
    clickhouse: ClickHouseSettings


@lru_cache
def get_settings() -> Settings:
    return Settings(GeneratorSettings(), ClickHouseSettings())
