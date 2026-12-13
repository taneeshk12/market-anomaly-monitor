-- Between an FX series' first and last day, rates must exist on exactly the TARGET working days.
with bounds as (
    select instrument_key, min(date) as first_date, max(date) as last_date
    from {{ ref('stg_warehouse__fx_daily') }}
    group by instrument_key
)

select b.instrument_key, d.date, d.is_target_day, f.rate
from bounds b
join {{ ref('stg_warehouse__dates') }} d on d.date between b.first_date and b.last_date
left join {{ ref('stg_warehouse__fx_daily') }} f on f.instrument_key = b.instrument_key and f.date = d.date
where d.is_target_day <> (f.rate is not null)
