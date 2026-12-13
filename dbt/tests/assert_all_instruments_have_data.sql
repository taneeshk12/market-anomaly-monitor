-- A symbol that silently stops matching the source would otherwise just disappear.
select i.symbol
from {{ ref('stg_warehouse__instruments') }} i
left join {{ ref('fct_market_daily') }} f using (instrument_key)
where f.instrument_key is null
