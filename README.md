# Market Data Platform and Anomaly Monitor

Loads daily euro exchange rates (ECB) and crypto prices (Binance) into a tested PostgreSQL warehouse. It is the
base for a monitor that will flag unusual price and volume moves and explain each alert with the data behind it.

This is an analysis and engineering project. It does not predict prices, and nothing in it is trading advice.

**Status:** ingestion, warehouse and dbt models work locally. Anomaly detection, AWS deployment, Airflow and the
dashboard are not built yet.

## Architecture

```mermaid
flowchart LR
    ECB[ECB Data Portal API] --> ING[Python ingestion<br/>validate, upsert]
    BIN[Binance daily and monthly files] -->|SHA-256 check| ING
    ING --> PG[(PostgreSQL<br/>star schema)]
    PG --> DBT[dbt<br/>staging, intermediate, marts<br/>data tests]
    DBT --> MART[fct_market_daily]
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
make test
```

After that, `make daily` loads the last 10 days, checks freshness and rebuilds the models.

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

## Limits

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
