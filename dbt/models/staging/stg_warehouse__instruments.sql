select instrument_key, source, symbol, name, asset_class, base_currency, quote_currency
from {{ source('warehouse', 'dim_instrument') }}
