-- Crypto trades every day, so consecutive rows must be one day apart.
select symbol, date, days_since_previous
from {{ ref('fct_market_daily') }}
where asset_class = 'crypto' and days_since_previous <> 1
