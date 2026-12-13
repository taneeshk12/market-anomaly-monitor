-- What is in the warehouse, per instrument. Source of the numbers in the README.
select
    symbol,
    asset_class,
    min(date)                                           as first_date,
    max(date)                                           as last_date,
    count(*)                                            as days_with_data,
    min(log_return)                                     as lowest_log_return,
    max(log_return)                                     as highest_log_return
from {{ ref('fct_market_daily') }}
group by symbol, asset_class
