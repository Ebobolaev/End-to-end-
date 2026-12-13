CREATE DATABASE IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS analytics.dim_users
(
    user_id UInt64,
    name String,
    city String,
    segment String,
    registration_date Date
)
ENGINE = ReplacingMergeTree()
ORDER BY user_id;

CREATE TABLE IF NOT EXISTS analytics.dim_products
(
    product_id UInt64,
    category String,
    base_price Float64
)
ENGINE = ReplacingMergeTree()
ORDER BY product_id;

CREATE TABLE IF NOT EXISTS analytics.fact_orders
(
    order_id UInt64,
    line_number UInt32,
    timestamp DateTime,
    user_id UInt64,
    product_id UInt64,
    quantity UInt32,
    price Float64,
    discount Float64
)
ENGINE = MergeTree()
PARTITION BY toDate(timestamp)
ORDER BY (timestamp, order_id, line_number);

CREATE TABLE IF NOT EXISTS analytics.orders_by_minute
(
    minute DateTime,
    category String,
    city String,
    segment String,
    orders_count UInt64,
    items_sold UInt64,
    revenue Float64
)
ENGINE = SummingMergeTree()
PARTITION BY toYYYYMM(minute)
ORDER BY (minute, category, city, segment);

CREATE MATERIALIZED VIEW IF NOT EXISTS analytics.orders_by_minute_mv
TO analytics.orders_by_minute
AS
SELECT
    toStartOfMinute(f.timestamp) AS minute,
    p.category AS category,
    u.city AS city,
    u.segment AS segment,
    count() AS orders_count,
    sum(f.quantity) AS items_sold,
    sum(f.quantity * f.price * (1 - f.discount)) AS revenue
FROM analytics.fact_orders AS f
LEFT JOIN analytics.dim_products AS p ON f.product_id = p.product_id
LEFT JOIN analytics.dim_users AS u ON f.user_id = u.user_id
GROUP BY minute, category, city, segment;