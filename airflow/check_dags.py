"""CI check: the DAG folder loads without errors and contains the expected DAG with its five tasks."""

from airflow.dag_processing.dagbag import DagBag

bag = DagBag()  # reads AIRFLOW__CORE__DAGS_FOLDER
assert not bag.import_errors, bag.import_errors
dag = bag.dags["market_daily"]
assert sorted(dag.task_ids) == ["build_models", "check_freshness", "detect", "ingest_binance", "ingest_ecb"]
print(f"OK: {sorted(bag.dags)} with {len(dag.task_ids)} tasks")
