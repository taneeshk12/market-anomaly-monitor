# The daily job: ingestion, dbt and detection. Contains no passwords; they are passed in when it runs.
FROM python:3.11-slim AS build
COPY requirements.txt requirements-dbt.txt /
RUN python -m venv /venv && /venv/bin/pip install --no-cache-dir -r /requirements.txt
RUN python -m venv /venv-dbt && /venv-dbt/bin/pip install --no-cache-dir -r /requirements-dbt.txt

# Second stage: only the installed packages and our code, without the build leftovers.
FROM python:3.11-slim
RUN useradd --create-home app
COPY --from=build /venv /venv
COPY --from=build /venv-dbt /venv-dbt
WORKDIR /app
COPY . .
RUN cp dbt/profiles.example.yml dbt/profiles.yml && mkdir -p data/raw && chown app data/raw
ENV PATH=/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DBT=/venv-dbt/bin/dbt \
    DBT_TARGET_PATH=/tmp/dbt/target \
    DBT_LOG_PATH=/tmp/dbt/logs
USER app
CMD ["scripts/daily.sh"]
