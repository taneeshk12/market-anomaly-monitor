select f.instrument_key, d.date, f.rate, f.loaded_at
from {{ source('warehouse', 'fact_fx_daily') }} f
join {{ source('warehouse', 'dim_date') }} d using (date_key)
