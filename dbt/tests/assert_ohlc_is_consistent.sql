select *
from {{ ref('stg_warehouse__price_daily') }}
where high < low or high < greatest(open, close) or low > least(open, close)
