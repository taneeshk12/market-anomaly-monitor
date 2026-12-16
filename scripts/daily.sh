#!/bin/sh
# The daily run. Stops at the first failure with an error status, so the scheduler notices.
# Arguments go to the ingestion, e.g. `scripts/daily.sh --backfill` for the first run on an empty database.
set -eu
cd "$(dirname "$0")/.."
DBT="${DBT:-$PWD/.venv-dbt/bin/dbt}"

echo "== 1/5 ingest"
python -m ingestion "$@"
cd dbt
echo "== 2/5 check freshness"
"$DBT" --no-use-colors source freshness --profiles-dir . --project-dir .
echo "== 3/5 build and test models"
"$DBT" --no-use-colors build --profiles-dir . --project-dir .
cd ..
echo "== 4/5 detect"
python -m detection
echo "== 5/5 public snapshot"
if [ -n "${SNAPSHOT_BUCKET:-}" ]; then
  python -m app.snapshot
else
  echo "SNAPSHOT_BUCKET not set: skipped"
fi
echo "== done"
