"""The daily run as an Airflow DAG: the same steps as scripts/daily.sh, but as separate tasks.

    ingest_ecb ──┐
                 ├─> check_freshness ─> build_models ─> detect
    ingest_binance

Compared with the shell script, Airflow adds: the two downloads run side by side, a failed download is retried
on its own, every step has its own log and duration, and a failed step can be rerun without the steps before it.
"""

from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

CODE = "cd /opt/mam && "
PYTHON = "$MAM_PYTHON"
DBT = "cd /opt/mam/dbt && $DBT --no-use-colors"

with DAG(
    dag_id="market_daily",
    description="Load ECB and Binance data, build and test the models, save alerts",
    schedule="0 18 * * *",  # after the ECB rates (around 16:00) and the Binance files, as on AWS
    start_date=pendulum.datetime(2026, 12, 1, tz="Europe/Berlin"),
    catchup=False,  # missed days need no separate runs: every run reloads the last 10 days
    max_active_runs=1,
    default_args={"retries": 0},
    tags=["market-anomaly-monitor"],
) as dag:
    # Source servers sometimes fail for a moment, so downloads are tried again. Later steps are not: a failed test
    # or a missing day will not fix itself in ten minutes.
    downloads = [
        BashOperator(
            task_id=f"ingest_{source}",
            bash_command=f"{CODE}{PYTHON} -m ingestion --source {source}",
            retries=2,
            retry_delay=timedelta(minutes=10),
            execution_timeout=timedelta(minutes=30),
        )
        for source in ("ecb", "binance")
    ]
    freshness = BashOperator(
        task_id="check_freshness",
        bash_command=f"{DBT} source freshness --profiles-dir . --project-dir .",
    )
    models = BashOperator(
        task_id="build_models",
        bash_command=f"{DBT} build --profiles-dir . --project-dir .",
        execution_timeout=timedelta(minutes=30),
    )
    detect = BashOperator(
        task_id="detect",
        bash_command=f"{CODE}{PYTHON} -m detection",
    )

    downloads >> freshness >> models >> detect
