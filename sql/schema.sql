-- Star schema owned by the Python ingestion (schema `public`). dbt only reads from it.
-- Idempotent: safe to run before every load.

create table if not exists dim_instrument (
    instrument_key  integer generated always as identity primary key,
    source          text not null check (source in ('ecb', 'binance')),
    symbol          text not null,
    name            text not null,
    asset_class     text not null check (asset_class in ('fx', 'crypto')),
    base_currency   text not null,
    quote_currency  text not null,
    unique (source, symbol)
);

create table if not exists dim_date (
    date_key            integer primary key,      -- yyyymmdd
    date                date not null unique,
    year                smallint not null,
    month               smallint not null,
    iso_weekday         smallint not null,        -- 1 = Monday
    is_weekend          boolean not null,
    is_target_holiday   boolean not null,         -- TARGET closing day on a fixed or Easter-based date
    is_target_day       boolean not null,         -- ECB publishes reference rates
    ecb_fixing_at_utc   timestamptz               -- 14:15 Frankfurt local time; null when no rate is published
);

-- ECB euro reference rates: units of quote currency per 1 EUR. Information only, not trading prices.
create table if not exists fact_fx_daily (
    instrument_key  integer not null references dim_instrument,
    date_key        integer not null references dim_date,
    rate            numeric(20, 8) not null check (rate > 0),
    loaded_at       timestamptz not null default now(),   -- first load or last value change
    primary key (instrument_key, date_key)
);

-- Binance spot daily klines. A day is a UTC day.
create table if not exists fact_price_daily (
    instrument_key  integer not null references dim_instrument,
    date_key        integer not null references dim_date,
    open            numeric(28, 10) not null check (open > 0),
    high            numeric(28, 10) not null check (high > 0),
    low             numeric(28, 10) not null check (low > 0),
    close           numeric(28, 10) not null check (close > 0),
    volume          numeric(32, 10) not null check (volume >= 0),
    quote_volume    numeric(32, 10) not null check (quote_volume >= 0),
    trade_count     bigint not null check (trade_count >= 0),
    source_file     text not null,
    loaded_at       timestamptz not null default now(),
    primary key (instrument_key, date_key),
    check (high >= greatest(open, close, low)),
    check (low <= least(open, close))
);

-- Output of detection/: one row per detector, instrument and day that looked unusual.
create table if not exists fact_alert (
    detector        text not null,
    instrument_key  integer not null references dim_instrument,
    date_key        integer not null references dim_date,
    return_score    double precision,
    volume_score    double precision,
    explanation     text not null,
    primary key (detector, instrument_key, date_key)
);
