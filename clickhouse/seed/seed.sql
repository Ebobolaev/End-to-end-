INSERT INTO analytics.dim_users
SELECT
    number + 1,
    concat('User ', toString(number + 1)),
    arrayElement(['Москва', 'СПб', 'Казань', 'Новосибирск', 'Владивосток'], (number % 5) + 1),
    arrayElement(['new', 'regular', 'vip'], (number % 3) + 1),
    toDate('2026-01-01') + (number % 300)
FROM numbers(100);

INSERT INTO analytics.dim_products
SELECT
    number + 1,
    arrayElement(['Электроника', 'Одежда', 'Дом', 'Спорт', 'Книги'], (number % 5) + 1),
    round(100 + (rand(number) % 900), 2)
FROM numbers(50);

INSERT INTO analytics.fact_orders
SELECT
    (number / 3) + 1,
    (number % 3) + 1,
    now() - toIntervalMinute(number % 1440),
    (rand(number) % 100) + 1,
    (rand(number * 7) % 50) + 1,
    if(number % 97 = 0, 60, (rand(number * 3) % 5) + 1),
    round(100 + (rand(number * 11) % 900), 2),
    round((rand(number * 13) % 20) / 100, 2)
FROM numbers(1000);
