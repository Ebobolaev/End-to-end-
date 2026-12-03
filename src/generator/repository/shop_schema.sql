CREATE TABLE IF NOT EXISTS dim_users (
    user_id UInt64,
    name String,
    city LowCardinality(String),
    segment LowCardinality(String),
    registration_date Date
)
ENGINE = MergeTree
ORDER BY user_id;

CREATE TABLE IF NOT EXISTS dim_products (
    product_id UInt64,
    category LowCardinality(String),
    base_price Decimal(12, 2)
)
ENGINE = MergeTree
ORDER BY product_id;

CREATE TABLE IF NOT EXISTS fact_orders (
    order_id UInt64,
    line_number UInt16,
    timestamp DateTime64(3, 'UTC'),
    user_id UInt64,
    product_id UInt64,
    quantity UInt32,
    price Decimal(12, 2),
    discount Decimal(5, 2)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(timestamp)
ORDER BY (order_id, line_number)
SETTINGS non_replicated_deduplication_window = 256;

CREATE MATERIALIZED VIEW IF NOT EXISTS fact_orders_by_minute
ENGINE = SummingMergeTree
PARTITION BY toYYYYMM(minute)
ORDER BY (minute, category, city)
SETTINGS non_replicated_deduplication_window = 256
AS
SELECT
    toStartOfMinute(orders.timestamp) AS minute,
    products.category AS category,
    users.city AS city,
    count() AS positions_count,
    sum(orders.quantity) AS total_quantity,
    sum(orders.quantity * orders.price * (100 - orders.discount) / 100) AS revenue
FROM fact_orders AS orders
INNER JOIN dim_users AS users ON orders.user_id = users.user_id
INNER JOIN dim_products AS products ON orders.product_id = products.product_id
GROUP BY minute, category, city;
