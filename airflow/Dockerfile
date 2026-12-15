# Airflow with the daily job inside. Same requirements files as the job image, in separate environments:
# Airflow, the pipeline and dbt each keep their own package versions.
FROM apache/airflow:3.4.1-python3.11
COPY requirements.txt requirements-dbt.txt /tmp/
RUN python -m venv /home/airflow/venv && /home/airflow/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt \
 && python -m venv /home/airflow/venv-dbt && /home/airflow/venv-dbt/bin/pip install --no-cache-dir -r /tmp/requirements-dbt.txt
COPY --chown=airflow:root ingestion /opt/mam/ingestion
COPY --chown=airflow:root detection /opt/mam/detection
COPY --chown=airflow:root sql /opt/mam/sql
COPY --chown=airflow:root dbt /opt/mam/dbt
RUN cp /opt/mam/dbt/profiles.example.yml /opt/mam/dbt/profiles.yml && mkdir -p /opt/mam/data/raw
COPY --chown=airflow:root airflow/dags /opt/mam/dags
ENV AIRFLOW__CORE__DAGS_FOLDER=/opt/mam/dags \
    MAM_PYTHON=/home/airflow/venv/bin/python \
    DBT=/home/airflow/venv-dbt/bin/dbt \
    DBT_TARGET_PATH=/tmp/dbt/target \
    DBT_LOG_PATH=/tmp/dbt/logs
