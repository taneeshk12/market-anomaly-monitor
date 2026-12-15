# Data sources, licences and attribution

Terms checked on **2026-12-13**. Raw files are not committed to this repository.

## ECB euro foreign exchange reference rates (used)

- Data: ECB Data Portal, SDMX API, dataset `EXR`, series `D.<currency>.EUR.SP00.A`. No key needed.
- Terms: <https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html>
- Description: <https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html>
- Free use is allowed if the information is reproduced accurately and the ECB is cited as the source.
  Modifications, such as calculated growth rates, must be stated explicitly.
- Published around 16:00 CET on TARGET working days. The ECB strongly discourages using the rates for
  transactions, so they are not presented here as trading prices.

**Attribution:** Source: European Central Bank (ECB), euro foreign exchange reference rates.
Returns and all other derived figures are calculations by this project, not ECB data.


## ECB monetary policy decision dates (used in the announcement study)

- Dates of the scheduled decisions, each with its press release:
  https://www.ecb.europa.eu/press/govcdec/mopo/html/index.en.html (yearly lists). Read on 2026-12-15.
- 55 dates from 2020-01-23 to 2026-10-29 in `analysis/ecb_decision_days.csv`. Same terms as the ECB rates above:
  cite the ECB as the source.

## Binance public data (used)

- Data: <https://data.binance.vision>, spot daily klines. Documentation: <https://github.com/binance/binance-public-data>
- Terms: <https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md>
  (last updated 2026-08-26)
- Licence of the data: **CC BY-NC-SA 4.0**. The repository's README says MIT, but the dataset terms are the
  specific and stricter document, so this project follows those.
- Allowed: academic research, non-commercial open educational projects and similar. Not allowed: commercial
  use, live proprietary trading, paid signals, or reselling or hosting the data.
- Shared derivatives need attribution and the same licence.
- The terms also incorporate Binance's general Terms of Use
  (<https://www.binance.com/en/about-legal/terms>). **Not yet read.**

**Attribution:** Contains data from Binance Vision (data.binance.vision), licensed under CC BY-NC-SA 4.0.
Returns and all other derived figures are calculations by this project.

## Deutsche Börse Public Data Set (not used)

Checked on 2026-12-13 and no longer publicly available:

- The documentation repository `github.com/Deutsche-Boerse/dbg-pds` returns 404.
- The S3 buckets `deutsche-boerse-xetra-pds` and `deutsche-boerse-eurex-pds` refuse anonymous access (HTTP 403),
  both for listing and for a sample file from 2018.
