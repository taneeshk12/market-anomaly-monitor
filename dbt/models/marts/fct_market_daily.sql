-- One row per instrument and day with data; the input for anomaly detection.
with with_previous as (
    select
        *,
        lag(price) over w as previous_price,
        lag(date) over w  as previous_date
    from {{ ref('int_observations_daily') }}
    window w as (partition by instrument_key order by date)
)

select
    o.instrument_key,
    i.symbol,
    i.asset_class,
    o.date,
    o.price,
    o.high,
    o.low,
    o.volume,
    o.quote_volume,
    o.trade_count,
    o.date - o.previous_date                as days_since_previous,
    ln(o.price / o.previous_price)          as log_return,
    (o.high - o.low) / o.low                as range_share
from with_previous o
join {{ ref('stg_warehouse__instruments') }} i using (instrument_key)
