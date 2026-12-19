import random
from datetime import UTC, datetime

from generator.generation.anomalies import AnomalyPolicy
from generator.generation.catalog import ShopCatalog
from generator.generation.orders import BatchGenerator
from generator.repository.in_memory import InMemoryRepository


def build(seed=42):
    catalog = ShopCatalog(30, 15, seed)
    policy = AnomalyPolicy(0.0, 3.0, random.Random(seed))
    gen = BatchGenerator(catalog.users, catalog.products, seed, policy)
    return catalog, gen


def test_catalog_has_expected_dimension_fields_and_unique_ids():
    catalog, _ = build()
    assert len(catalog.users) == 30 and len(catalog.products) == 15
    assert len({u.user_id for u in catalog.users}) == 30
    assert len({p.product_id for p in catalog.products}) == 15
    assert all(u.city and u.segment and u.registration_date for u in catalog.users)
    assert all(p.category and p.base_price > 0 for p in catalog.products)


def test_order_lines_follow_domain_and_composite_key():
    catalog, gen = build()
    lines = gen.generate_sequence(datetime(2026, 1, 1, tzinfo=UTC), 100, 60)
    keys = {(x.order_id, x.line_number) for x in lines}
    assert len(keys) == len(lines)
    assert all(x.user_id in {u.user_id for u in catalog.users} for x in lines)
    assert all(x.product_id in {p.product_id for p in catalog.products} for x in lines)
    assert all(1 <= x.quantity <= 5 for x in lines)
    assert all(0 <= x.discount <= 100 for x in lines)


def test_seed_reproduces_generated_facts():
    _, a = build(9)
    _, b = build(9)
    at = datetime(2026, 1, 1, tzinfo=UTC)
    assert a.generate_sequence(at, 20, 60) == b.generate_sequence(at, 20, 60)


def test_in_memory_repository_dimensions_and_fact():
    catalog, gen = build()
    repo = InMemoryRepository()
    repo.insert_users(catalog.users)
    repo.insert_products(catalog.products)
    rows = gen.generate_sequence(datetime(2026, 1, 1, tzinfo=UTC), 10, 60)
    repo.insert_order_lines(rows)
    assert len(repo.users) == 30 and len(repo.products) == 15
    assert len(repo.order_lines) == 10
    assert repo.max_order_id() == max(x.order_id for x in rows)


def test_service_once_loads_dimensions_before_fact_rows():
    import threading

    from generator.config import GeneratorSettings
    from generator.retry import RetryPolicy
    from generator.service.generator import GeneratorService

    _, gen = build()
    settings = GeneratorSettings(
        _env_file=None,
        batch_size=12,
        backfill_start="2026-01-01T00:00:00",
        backfill_step_seconds=60,
        user_count=30,
        product_count=15,
        anomaly_probability=0.0,
    )
    repo = InMemoryRepository()
    service = GeneratorService(
        settings=settings,
        batch_generator=gen,
        repository=repo,
        retry=RetryPolicy(2, 0, 0),
        stop_event=threading.Event(),
        clock=lambda: datetime(2026, 1, 1, tzinfo=UTC),
    )
    service.run_once()
    user_ids = {u.user_id for u in repo.users}
    product_ids = {p.product_id for p in repo.products}
    assert len(repo.order_lines) == 12
    assert all(x.user_id in user_ids and x.product_id in product_ids for x in repo.order_lines)
