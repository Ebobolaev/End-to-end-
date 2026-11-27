import os

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

SQLALCHEMY_DATABASE_URI = (
    f"postgresql://{os.environ['POSTGRES_SUPERSET_USER']}:"
    f"{os.environ['POSTGRES_SUPERSET_PASSWORD']}@"
    f"superset-db:5432/{os.environ['POSTGRES_SUPERSET_DB']}"
)

CACHE_CONFIG = {
    "CACHE_TYPE": "RedisCache",
    "CACHE_DEFAULT_TIMEOUT": 300,
    "CACHE_KEY_PREFIX": "superset_",
    "CACHE_REDIS_URL": (
        f"redis://:{os.environ['REDIS_SUPERSET_PASSWORD']}@"
        f"superset-redis:6379/0"
    ),
}

SQLLAB_TIMEOUT = 300
SUPERSET_WEBSERVER_TIMEOUT = 300

FEATURE_FLAGS = {
    "DASHBOARD_NATIVE_FILTERS": True,
    "DASHBOARD_CROSS_FILTERS": True,
}