from generator.config import ClickHouseSettings, GeneratorSettings


def test_shop_defaults():
    g = GeneratorSettings(_env_file=None)
    c = ClickHouseSettings(_env_file=None)
    assert g.user_count == 1000
    assert g.product_count == 300
    assert g.batch_size == 1000
    assert c.database == "analytics"
