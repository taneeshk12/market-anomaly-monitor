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

## ECB surprise data (EA-MPD), used by the ECB study only

- **What:** Euro Area Monetary Policy Event-Study Database, https://www.ecb.europa.eu/pub/pdf/annex/Dataset_EA-MPD.xlsx,
  version of 4 November 2025 (SHA-256 `f417fb861a305e3cbb871a7571c4899ba6bca003d9e087024d2f3f0744426cef`).
- **Citation:** Altavilla, C., Brugnolini, L., Gürkaynak, R. S., Motto, R. and Ragusa, G. (2019), "Measuring Euro
  Area Monetary Policy", *Journal of Monetary Economics* 108, 162–179. Source: European Central Bank.
- **Terms:** the ECB website's copyright notice (https://www.ecb.europa.eu/services/disclaimer/html/index.en.html)
  allows free use if the information appears accurately, the ECB is cited as the source, and any modification is
  stated. We take absolute values and ranks of the published changes.
- **Not redistributed:** `make surprises` downloads it to `data/external/` (git-ignored) and refuses another version.

## Federal Reserve FOMC dates, used by the ECB study only

- **What:** rate announcement days (last day of each meeting, plus the unscheduled announcements of 3 and 15 March
  2020) from https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm and
  https://www.federalreserve.gov/monetarypolicy/fomchistorical2020.htm, stored in
  `analysis/fomc_announcement_days.csv`. The entry of 22 August 2025, listed as a "notation vote" and not as a meeting, is left out.
- **Not used:** US CPI release dates. The official BLS schedule refused automated access (HTTP 403).

## Binance hourly klines, used by the ECB study only

- **What:** monthly `1h` spot kline files for the five pairs, November 2019 to November 2026, from the same archive
  and under the same terms as the daily files (https://data.binance.vision), each checked against its published
  SHA-256. `make hourly` downloads them to `data/raw/binance_1h/` (git-ignored); nothing is loaded into the warehouse.
