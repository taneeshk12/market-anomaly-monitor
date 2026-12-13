select p.instrument_key, d.date, p.open, p.high, p.low, p.close, p.volume, p.quote_volume, p.trade_count, p.loaded_at
from {{ source('warehouse', 'fact_price_daily') }} p
join {{ source('warehouse', 'dim_date') }} d using (date_key)
