-- Both sources in one shape. `price` is the ECB reference rate or the Binance close.
-- The two are taken at different times of day: 14:15 Frankfurt time versus the end of the UTC day.
select
    instrument_key,
    date,
    rate            as price,
    null::numeric   as high,
    null::numeric   as low,
    null::numeric   as volume,
    null::numeric   as quote_volume,
    null::bigint    as trade_count
from {{ ref('stg_warehouse__fx_daily') }}
union all
select instrument_key, date, close, high, low, volume, quote_volume, trade_count
from {{ ref('stg_warehouse__price_daily') }}
