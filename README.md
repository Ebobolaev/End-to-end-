# Stream Analytics — потоковая аналитика интернет-магазина

Учебный проект по дисциплине «Аналитика данных». Генератор создаёт историю продаж и продолжает писать новые позиции заказов в ClickHouse. Jupyter позволяет анализировать продажи и находить выбросы. Apache Superset предназначен для BI-дашборда.

Группа Б9124-09.03.01цд. Вакуленко Владимир Евгеньевич, Никитенко Георгий Валерьевич.

## Архитектура

```mermaid
flowchart LR
    G["Python-генератор"] --> F["ClickHouse · fact_orders"]
    D["Справочники"] --> M["Поминутная витрина"]
    F --> M
    F --> J["Jupyter · анализ продаж"]
    D --> J
    M -.-> S["Superset · BI"]
    S --> P["PostgreSQL · метаданные"]
    S --> R["Redis · кэш"]
```

Пунктирная связь показывает, куда нужно подключить набор данных Superset при интеграции дашборда с обновлённой схемой. Существующая инфраструктура Superset находится в `superset/`.

## Запуск

В PowerShell скопируйте шаблон командой `Copy-Item .env.example .env`. В Bash используйте `cp .env.example .env`.

```bash
docker compose up -d --build clickhouse generator jupyter
docker compose logs -f generator
```

Дождитесь сообщения `Batch inserted`. Откройте Jupyter, введите `JUPYTER_TOKEN` из `.env`, затем откройте `analysis.ipynb` и выполните все ячейки. В ноутбуке три запроса и два графика. Он считает заказы по часам UTC, сравнивает выручку по категориям и ищет аномальные количества и цены.

Команда `docker compose up -d --build` дополнительно поднимает Superset, PostgreSQL и Redis. Команда `docker compose down` останавливает сервисы с сохранением именованных томов.

| Сервис | Адрес | Параметры доступа |
| --- | --- | --- |
| ClickHouse | `localhost:8123` (HTTP), `localhost:9000` (TCP) | `CLICKHOUSE_USER`, `CLICKHOUSE_PASSWORD`, `CLICKHOUSE_DB` |
| JupyterLab | [localhost:8888](http://localhost:8888) | `JUPYTER_TOKEN` |
| Superset | [localhost:8088](http://localhost:8088) | `SUPERSET_ADMIN_USERNAME`, `SUPERSET_ADMIN_PASSWORD` |
| PostgreSQL | `superset-db:5432` в сети Compose | `POSTGRES_SUPERSET_*` |
| Redis | `superset-redis:6379` в сети Compose | `REDIS_SUPERSET_PASSWORD` |

## Схема продаж

| Таблица | Поля |
| --- | --- |
| `dim_users` | `user_id`, `name`, `city`, `segment`, `registration_date` |
| `dim_products` | `product_id`, `category`, `base_price` |
| `fact_orders` | `order_id`, `line_number`, `timestamp`, `user_id`, `product_id`, `quantity`, `price`, `discount` |

Одна строка `fact_orders` описывает один товар в конкретной позиции заказа. Составной ключ позиции — `(order_id, line_number)`. Все позиции заказа имеют одного покупателя и время в UTC. `price` — цена единицы до скидки в рублях. `discount` — процент скидки. Выручка по позиции равна `quantity × price × (1 − discount / 100)`.

При старте генератор выполняет `src/generator/repository/shop_schema.sql` и загружает справочники. Витрина `fact_orders_by_minute` агрегирует новые записи по минуте, категории и городу. Для чтения витрины используйте `SUM(positions_count)` и `SUM(revenue)` с нужной группировкой. Работающие наборы данных, основанные на черновой схеме `users/orders`, следует переключить на новую витрину при сборке дашборда.

## Генератор

| Переменная | Назначение | По умолчанию |
| --- | --- | --- |
| `GENERATOR_HISTORY_DAYS` | Сколько дней истории заполнить при первом запуске | `7` |
| `GENERATOR_INTERVAL` | Интервал записи новых позиций в секундах | `2` |
| `GENERATOR_BATCH_SIZE` | Максимум позиций в одном пакете | `1000` |
| `GENERATOR_SEED` | Начальное значение для псевдослучайных данных | `42` |
| `GENERATOR_ANOMALY_RATE` | Вероятность выброса в позиции | `0.01` |

Интервал между заказами зависит от часа суток, времени года и долгосрочного тренда. При временной недоступности ClickHouse генератор повторяет попытку с растущей задержкой. SIGINT и SIGTERM останавливают цикл. При повторном запуске генератор продолжает нумерацию заказов и дозаполняет пропущенный период.

Для каждой базы используйте один экземпляр генератора и сохраняйте значение `GENERATOR_SEED` между запусками, чтобы идентификаторы справочников описывали тех же покупателей и товары. Составной ключ обеспечивается при генерации, поскольку сортировочный ключ MergeTree сам по себе допускает дубликаты.

Локальная проверка модели без ClickHouse (Python 3.12):

```bash
uv run python -m generator --once
uv run pytest
```
