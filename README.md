# Market Data Platform and Anomaly Monitor

Every day this pipeline loads euro exchange rates (ECB) and crypto prices (Binance) into a tested PostgreSQL
warehouse, flags unusual price and volume moves, and explains each alert with the numbers behind it. It is an
analysis and engineering project: it does not predict prices, and nothing in it is trading advice.

**Live dashboard:** <https://market-anomaly-monitor.streamlit.app> (updated daily by the job on AWS).

![Dashboard: BTC/USDT daily close over one year with alert days marked by kind](docs/images/dashboard.png)

## What runs where

| Part | Where it has run | Proof |
|---|---|---|
| Ingestion, warehouse, dbt models and tests, detector | Daily on AWS; also locally and in CI on every push | 151 unit and integration tests, 40 dbt models and tests |
| Daily job as a Docker image | On AWS (ECS Fargate, daily at 18:00); also locally and in CI | CI builds the image and runs dbt and detection from it; the deploy workflow pushes it to AWS |
| Daily job as an Airflow DAG | Locally only, as an alternative to the AWS schedule ([airflow/](airflow/README.md)) | Screenshot below, CI loads the DAG |
| AWS: network, RDS, ECR, ECS Fargate, schedule, failure alerts | **Real AWS**, eu-north-1, since 2026-12-16 ([infra/](infra/README.md)); before that in a local emulator (Floci) | First run with full history: 3.5 minutes, exit code 0, 40 of 40 dbt models and tests, 754 alerts. Scheduled runs 2026-12-17 to 2026-12-26: 9 of 10 finished and updated the public snapshot; on 2026-12-22 the ECB API timed out, the failure rule and alarm fired, and the next run re-loaded the missed days. Email delivery not verified yet |
| Image deploy from GitHub with OIDC, no stored keys | GitHub Actions to AWS | Sign-in and push to ECR work (deploys after CI on `main`) |
| Dashboard | Locally (`make dashboard`), and publicly on Streamlit Community Cloud from a daily snapshot | Screenshot above; [live link](https://market-anomaly-monitor.streamlit.app) |

![Airflow: one run of the market_daily DAG, all five steps successful in 21 seconds](docs/images/airflow-run.png)

## Architecture

```mermaid
flowchart LR
    ECB[ECB Data Portal API] --> ING[Python ingestion<br/>validate, upsert]
    BIN[Binance daily files] -->|SHA-256 check| ING
    ING --> PG[(PostgreSQL<br/>star schema)]
    PG --> DBT[dbt<br/>staging, intermediate, marts<br/>tests, freshness]
    DBT --> DET[Detector<br/>robust z-score] --> ALERT[fact_alert<br/>with explanations]
    ALERT --> DASH[Streamlit dashboard]
    subgraph RUN[Runs as]
        SH[scripts/daily.sh in a Docker image]
        AF[Airflow DAG, local]
        AWS[ECS Fargate task at 18:00 on AWS,<br/>failure alerts by SNS]
    end
    ALERT --> SNAP[Daily snapshot in S3] --> PUB[Public dashboard<br/>Streamlit Community Cloud]
    RUN -.->|daily at 18:00| ING
```

## Results

| Question | Answer | Details |
|---|---|---|
| How often does it alert? | 754 alerts since 2020 for 12 instruments, about 2 a week | [Baseline detector](#baseline-detector) |
| Does it find known events? | 17 of 24 events (71%), 6 of 120 ordinary days flagged. Events drafted by an AI assistant, checked by hand (24 of 24); a small label set | [docs/EVALUATION.md](docs/EVALUATION.md) |
| Is a multivariate detector better? | No measurable difference on crypto (8 of 10 events each) | [Second detector](#second-detector-mahalanobis-distance-crypto-only) |
| Do markets move more on ECB decision days? | No: 0 of 17 comparisons significant, and robustness checks agree; only effects of about 1.5× or more could have been found. Surprise and hourly analyses give leads, not findings | [docs/ECB_REPORT.md](docs/ECB_REPORT.md) |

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
make dashboard         # http://localhost:8501
```

Other ways to run the same daily job:

```bash
make airflow-up        # Airflow on http://localhost:8085, the DAG starts paused
make practice-up       # the AWS setup in a local emulator, no account needed; then make practice-run
make practice-down     # remove it again
```

On real AWS: `terraform apply` in [infra/](infra/README.md), then the daily schedule runs it at 18:00.

After the first load, `make daily` loads the last 10 days, checks freshness, rebuilds the models and updates the alerts.

`make docker-daily` runs the same job inside its Docker image, the way it runs on AWS. The image has no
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

How the detection and evaluation layer was built, one box per commit. Labels and the second detector's limit were
committed before any scoring ([source of the diagram](docs/images/detection-architecture.mmd)):

![Detection and evaluation: scores, z-score and alerts; labels; evaluation; Mahalanobis detector; comparison](docs/images/detection-architecture.png)

Each day's log return and log volume are compared with the 60 observations before it, using the median and the
median absolute deviation. A score beyond ±3.5 raises an alert. The limit is a common rule of thumb, fixed before
looking at any labelled events. Each alert is explained from a template that only quotes the data, for example:

> 2020-03-12: BTC fell 39.5% against USDT (close 4,800). The price score is -23.9, unusual: a normal-sized move is
> about 2.1%. Volume was 4.8 times its usual level (score +4.5, unusual). Other crypto instruments with an unusual
> price move that day: 3 of 3 (BNBUSDT -44.1%, ETHUSDT -44.6%, XRPUSDT -34.9%).

### Evaluation

The event list was drafted by an AI assistant from news sources and **checked by hand by the project owner (24 of
24, 2026-12-16)**. It was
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

The **public dashboard** (<https://market-anomaly-monitor.streamlit.app>) never touches the database. After
detection, the daily job on AWS writes three small files to S3 (`app/snapshot.py`), and the public app reads those.
Crypto prices appear there only as an index (first day = 100), and the close price is left out of crypto alert
texts, because Binance data may not be republished as such.

### ECB rate-decision study

Do markets move more on the days of the ECB's 55 scheduled rate decisions (2020 to 2026)? Method fixed before the
results. Report with charts: [docs/ECB_REPORT.md](docs/ECB_REPORT.md); every number and the order in which
methods were fixed: [docs/ECB_STUDY.md](docs/ECB_STUDY.md) (`make study`).

- **No measurable difference:** 0 of 17 comparisons (moves of 7 euro rates and 5 crypto pairs, volume of the crypto
  pairs) are below 5% after correcting for the number of tests. The main one, EUR/USD: 1.06× the ordinary 2-day move.
- **Exploratory additions, each fixed before its results:** other windows, a matched comparison, the ECB's own
  surprise measure (EA-MPD, 47 decisions) with a Fed control, and hourly crypto data with a placebo. No result holds
  up as a finding. Two leads to test on new decisions: EUR/CHF moved more after bigger surprises, and crypto range
  and turnover were 6–18% higher in the announcement hours. The check that matters most: our daily EUR/USD move
  barely tracks the ECB's intraday reaction (ρ +0.15), so daily data misses most of it.
- With 55 days, only effects of roughly 1.5× or more could have been found. An association study: it cannot show
  cause, and it is not trading advice.
- Every method used, explained with small examples: [docs/ECB_METHODS_EXPLAINED.md](docs/ECB_METHODS_EXPLAINED.md).

## Limits

- **Labels are few and self-made.** 24 events and 120 random days; the events were drafted by an AI assistant and
  checked by hand. With so few labels the intervals are wide (recall 51% to 85%), and the events were chosen
  because they were large, which favours detection.
- **One period, public data only:** 2020 to 2026, 12 instruments chosen by hand, all still traded today, so the set
  is not representative.
- Alerts say that a move was unusual, not why it happened. Most alerts have no label, so it is unknown how many are useful.
- The two sources are measured at different times: ECB rates at 14:15 Frankfurt time, Binance closes at the end of
  the UTC day. Same-day moves are not directly comparable.
- An FX return after a weekend or holiday covers several days (`days_since_previous`).
- ECB rates have no volume, high or low.
- Crypto prices come from one exchange and are quoted in USDT, not US dollars.

## Cost and teardown

Runs on an AWS Free plan account (credits, no charges possible). Measured on 2026-12-27, 11 days after deployment:
$4.97 of usage, all paid from credits ($120 → $115.03), so $0 billed. Almost all of it is the database
(RDS $4.80, Secrets Manager $0.13, ECR/ECS/S3 about $0.01 each). At about $0.45 a day (≈ $14 a month) the credits
last longer than the plan itself (it ends 2027-06-16). The design avoids the usual cost traps (no NAT gateway, the smallest
database, one short task a day, logs kept 14 days, a 122 MB image), and `terraform destroy` removes everything
including the database, images and snapshot ([infra/README.md](infra/README.md)).

## Data licences

Source: European Central Bank (ECB), euro foreign exchange reference rates. Contains data from Binance Vision
(data.binance.vision), licensed under CC BY-NC-SA 4.0 (non-commercial). Returns and other derived figures are
calculated by this project. Details: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
