# Market Data Platform and Anomaly Monitor

Loads daily euro exchange rates (ECB) and crypto prices (Binance) into a tested PostgreSQL warehouse. It is the
base for a monitor that will flag unusual price and volume moves and explain each alert with the data behind it.

This is an analysis and engineering project. It does not predict prices, and nothing in it is trading advice.

**Status:** ingestion, warehouse, dbt models and a baseline anomaly detector work locally. A second
detector was compared with it. The evaluation is a first draft.
The daily job is packed in a Docker image. Its AWS setup is written in Terraform and tested against a local emulator,
not on real AWS yet ([infra/](infra/README.md)). It can also run as a local Airflow DAG ([airflow/](airflow/README.md)).
A local dashboard shows the alerts with their explanations ([app/](app/dashboard.py), `make dashboard`).

## Architecture

```mermaid
flowchart LR
    ECB[ECB Data Portal API] --> ING[Python ingestion<br/>validate, upsert]
    BIN[Binance daily and monthly files] -->|SHA-256 check| ING
    ING --> PG[(PostgreSQL<br/>star schema)]
    PG --> DBT[dbt<br/>staging, intermediate, marts<br/>data tests]
    DBT --> MART[fct_market_daily]
    MART --> DET[Baseline detector<br/>robust z-score] --> ALERT[fact_alert<br/>with explanations]
```

## What is loaded

As of 2026-12-13 (from `marts.mart_instrument_coverage`):

| Source | Instruments | Period | Rows |
|---|---|---|---|
| ECB reference rates | EUR against USD, GBP, JPY, CHF, CNY, SEK, PLN | 2020-01-02 to 2026-12-11 | 12,467 (7 × 1,781 days) |
| Binance spot, daily | BTC, ETH, BNB, XRP, SOL in USDT | 2020-01-01 (SOL: 2020-08-11) to 2026-12-12 | 12,467 (4 × 2,538 + 2,315 days) |

The equal totals are a coincidence.

## Run it

Needs Docker, Python 3.11 and make.

```bash
cp .env.example .env   # set a password
make install
make up
make backfill          # all history, about 3 minutes
make dbt-build
make detect            # score all days and save the alerts
make evaluate          # compare with the labels
make test
```

After that, `make daily` loads the last 10 days, checks freshness, rebuilds the models and updates the alerts.

`make docker-daily` runs the same job inside its Docker image, the way it will run in the cloud. The image has no
passwords in it, runs as a normal user and stops with an error status at the first failed step, so bad data never
reaches the detector. On an empty database, the first run needs the full history:
`docker compose run --rm daily scripts/daily.sh --backfill`.

## Design decisions

- **Repeatable loads.** Rows are upserted on instrument and day, and only changed values are written. Running the
  full backfill a second time inserted and updated 0 rows.
- **Bad data stops loudly.** A malformed row or failed checksum rejects the whole file. Other files still load, and
  the run exits with an error.
- **Missing days stay missing.** ECB rates exist only on TARGET working days. A dbt test compares them with a
  calendar calculated independently, including Easter.
- **Binance timestamps** changed from milliseconds to microseconds on 2025-01-01. The parser recognises both.
- **Freshness** is measured on the newest trading day, not on the load time, so a job that runs but receives
  nothing new is noticed.

## Baseline detector

Each day's log return and log volume are compared with the 60 observations before it, using the median and the
median absolute deviation. A score beyond ±3.5 raises an alert. The limit is a common rule of thumb, fixed before
looking at any labelled events. Each alert is explained from a template that only quotes the data, for example:

> 2020-03-12: BTC fell 39.5% against USDT (close 4,800). The price score is -23.9, unusual: a normal-sized move is
> about 2.1%. Volume was 4.8 times its usual level (score +4.5, unusual). Other crypto instruments with an unusual
> price move that day: 3 of 3 (BNBUSDT -44.1%, ETHUSDT -44.6%, XRPUSDT -34.9%).

### Evaluation (draft)

The event list was drafted by an AI assistant from news sources and **has not been checked by hand yet**. It was
committed before the first scoring run. Rules: [docs/LABELLING.md](docs/LABELLING.md). Every event with its scores:
[docs/EVALUATION.md](docs/EVALUATION.md).

| Robust z-score | Result |
|---|---|
| Events flagged (recall) | 17 of 24 (71%, 95% interval 51% to 85%) |
| Random ordinary days flagged | 6 of 120 (5%) |
| Precision on this label set | 17 of 23 (74%) |
| Alerts per week, 12 instruments | 2.1 |

What it misses:

- **News that barely moved the daily price**, such as the first ECB rate rise in 2022 or the approval of US bitcoin
  ETFs in 2024. A detector that sees only prices and volume cannot find these.
- **Moves just below the limit**, such as the UK mini-budget in 2022 (+3.1) and the German spending plans in 2025
  (+3.3 for EURUSD, while four other euro rates were flagged that day). It scores each instrument alone, so it does
  not use the fact that several moved together.

### Second detector: Mahalanobis distance (crypto only)

It scores price move, price range and volume together and takes into account how they normally move together. It
cannot be used for FX, because the ECB publishes no range or volume.

| Detector | Events flagged | Ordinary days flagged | Alerts per week, 5 instruments |
|---|---|---|---|
| Robust z-score, limit ±3.5 | 8 of 10 | 4 of 50 | 1.4 |
| Mahalanobis, limit 4.23 (fixed in advance) | 8 of 10 | 3 of 50 | 1.7 |
| Mahalanobis, same number of alerts as the z-score | 8 of 10 | 2 of 50 | 1.4 |

**No measurable difference.** Both find the same 8 events and miss the same 2. The difference on ordinary days is one
or two days out of 50, which can be chance. With equally many alerts (516 each), they agree on 401 days.

The z-score therefore stays the detector that saves alerts: it works for all 12 instruments, and its scores are easier
to explain.


### Dashboard

`make dashboard` opens a Streamlit page on http://localhost:8501: the newest data days, alert counts, one instrument's
price with its alert days marked (hover for the explanation), and the alert table. It reads the database with a
read-only connection.

### ECB rate-decision study

Do markets move more on the days of the ECB's 55 scheduled rate decisions (2020 to 2026)? Method fixed before the
results; details and every number in [docs/ECB_STUDY.md](docs/ECB_STUDY.md) (`make study`).

- **No measurable difference:** 0 of 17 comparisons (moves of 7 euro rates and 5 crypto pairs, volume of the crypto
  pairs) are below 5% after correcting for the number of tests. The main one, EUR/USD: 1.06× the ordinary 2-day move.
- With 55 days, only effects of roughly 1.5× or more could have been found. An association study: it cannot show
  cause, and it is not trading advice.

## Limits

- Alerts say that a move was unusual, not why it happened. Most alerts have no label, so it is unknown how many are useful.
- The two sources are measured at different times: ECB rates at 14:15 Frankfurt time, Binance closes at the end of
  the UTC day. Same-day moves are not directly comparable.
- An FX return after a weekend or holiday covers several days (`days_since_previous`).
- ECB rates have no volume, high or low.
- Crypto prices come from one exchange and are quoted in USDT, not US dollars.
- The instruments were chosen by hand and are all still traded today, so the set is not representative.

## Data licences

Source: European Central Bank (ECB), euro foreign exchange reference rates. Contains data from Binance Vision
(data.binance.vision), licensed under CC BY-NC-SA 4.0 (non-commercial). Returns and other derived figures are
calculated by this project. Details: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
