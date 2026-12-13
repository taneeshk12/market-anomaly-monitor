select date_key, date, year, month, iso_weekday, is_weekend, is_target_holiday, is_target_day, ecb_fixing_at_utc
from {{ source('warehouse', 'dim_date') }}
