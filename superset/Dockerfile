FROM apache/superset:latest

USER root

RUN /app/.venv/bin/python -m ensurepip --upgrade \
    && /app/.venv/bin/python -m pip install --upgrade pip

RUN /app/.venv/bin/pip install --no-cache-dir \
    clickhouse-connect \
    psycopg2-binary

USER superset