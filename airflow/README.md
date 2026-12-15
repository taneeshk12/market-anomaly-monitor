# Local Airflow

The daily job as an Airflow DAG ([dags/market_daily.py](dags/market_daily.py)), for running and watching it on this
machine. On AWS the same steps run as one container on a schedule ([infra/](../infra/README.md)); Airflow is not
deployed there.

```bash
make up            # the database, if not running
make airflow-up    # Airflow on http://localhost:8085, no login (open only on this machine)
make airflow-down  # stop it; the run history is kept
```

The DAG starts **paused**. Switch it on in the web page to run it every day at 18:00 Frankfurt time while the
container is up, or press the run button for a single run.

```
ingest_ecb ──┐
             ├─> check_freshness ─> build_models ─> detect
ingest_binance
```

What Airflow adds over [scripts/daily.sh](../scripts/daily.sh): the two downloads run side by side, a failed download
is tried twice more after 10 minutes, every step has its own log and duration, and a failed step can be rerun alone.

The image installs the same requirements files as the job image, in separate environments, so Airflow's own packages
cannot change the pipeline's. Airflow keeps its run history in SQLite (`airflow standalone`), which is fine for one
person on one machine and not meant for more.

Checked: a run triggered through the scheduler finished all five steps in 21 seconds on the local database, a step
with a wrong database password ended as failed, and CI loads the DAG on every push ([check_dags.py](check_dags.py)).
