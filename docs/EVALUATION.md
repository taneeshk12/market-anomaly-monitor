# Evaluation of the detectors

Written by `make evaluate`. Labels and scoring rule: [LABELLING.md](LABELLING.md).

**The event list is small and was drafted by an AI assistant. Checked by the project owner: 24 of 24 events.**

## Baseline, all instruments

| Robust z-score, limit ±3.5 | Result |
|---|---|
| Recall: events flagged | 71% (17 of 24; 95% interval 51% to 85%) |
| - crypto events | 80% (8 of 10; 95% interval 49% to 94%) |
| - FX events | 64% (9 of 14; 95% interval 39% to 84%) |
| Ordinary days flagged | 5% (6 of 120; 95% interval 2% to 10%) |
| Precision on this label set | 74% (17 of 23; 95% interval 54% to 87%) |
| Alerts per week, all instruments, whole history | 2.1 |

Precision depends on how many ordinary days are in the set, so it does not say what share of everyday alerts
is useful. The alerts per week cannot be split into right and wrong, because most days have no label.

### Every event

Scores are for the event date and the next day with data.

| Date | Instrument | Event | Price score | Volume score | Flagged |
|---|---|---|---|---|---|
| 2022-07-21 | EURUSD | [ECB raises rates for the first time in 11 years by more than expected](https://www.cnbc.com/2022/07/21/european-central-bank-raises-rates-by-50-basis-points-its-first-hike-in-11-years.html) | +0.0 / -0.1 | - / - | **no** |
| 2022-09-15 | ETHUSDT | [Ethereum completes the Merge to proof of stake](https://fortune.com/2022/09/15/ethereum-completes-merge-upgrade-shifts-to-proof-of-stake/) | -3.0 / -0.7 | +1.2 / -0.5 | **no** |
| 2022-09-20 | EURSEK | [Riksbank raises its policy rate by 1 percentage point](https://www.riksbank.se/en-gb/press-and-published/notices-and-press-releases/press-releases/2022/policy-rate-raised-by-1-percentage-point/) | +0.7 / +1.9 | - / - | **no** |
| 2022-09-23 | EURGBP | [UK mini-budget](https://www.irishtimes.com/business/2022/09/23/uks-biggest-tax-cuts-since-1972-trigger-crash-in-pound-bonds) | +2.5 / +3.1 | - / - | **no** |
| 2024-01-10 | BTCUSDT | [SEC approves spot bitcoin ETFs](https://www.axios.com/2024/01/10/sec-approves-spot-bitcoin-etfs-after-much-hype) | +0.5 / -0.4 | +2.1 / +2.0 | **no** |
| 2025-03-04 | EURUSD | [Germany plans a 500 billion euro fund and looser debt rules](https://www.morningstar.com/markets/german-fiscal-bazooka-sends-euro-bund-yields-surging) | +2.2 / +3.3 | - / - | **no** |
| 2025-04-08 | EURCNY | [China sets the yuan's daily rate past 7.20 per dollar](https://www.bloomberg.com/news/articles/2025-04-08/pboc-greenlights-yuan-weakness-with-fixing-past-7-2-per-dollar) | +0.7 / +3.3 | - / - | **no** |
| 2020-12-22 | XRPUSDT | [SEC sues Ripple over unregistered XRP sales](https://www.sec.gov/news/press-release/2020-338) | -3.0 / -10.9 | +1.0 / +1.9 | yes |
| 2021-02-08 | BTCUSDT | [Tesla discloses a $1.5 billion bitcoin purchase](https://www.bloomberg.com/news/articles/2021-02-08/tesla-invests-1-5-billion-in-bitcoin-plans-to-accept-cryptocurrency) | +3.8 / -0.3 | +1.4 / +0.8 | yes |
| 2021-05-19 | BTCUSDT | [Sell-off after Chinese industry bodies warn against crypto services](https://uk.finance.yahoo.com/news/bitcoin-crashes-three-month-low-122804864.html) | -5.7 / +3.7 | +4.9 / +3.4 | yes |
| 2021-09-07 | BTCUSDT | [El Salvador adopts bitcoin as legal tender](https://www.theblock.co/post/116791/bitcoin-plummets-10000-on-el-salvadors-first-day) | -3.4 / -0.5 | +5.8 / +1.4 | yes |
| 2022-02-24 | EURPLN | [Russia invades Ukraine](https://www.rte.ie/news/business/2022/0224/1282670-currency-movements) | +8.4 / -1.5 | - / - | yes |
| 2022-06-13 | ETHUSDT | [Crypto lender Celsius freezes withdrawals](https://www.bloomberg.com/news/articles/2022-06-13/crypto-lender-celsius-freezes-withdrawals-fueling-market-rout) | -4.1 / +0.2 | +3.8 / +3.1 | yes |
| 2022-06-16 | EURCHF | [Swiss National Bank raises rates unexpectedly](https://www.cnbc.com/2022/06/16/swiss-national-bank-unexpectedly-hikes-rates-by-half-a-point.html) | -6.0 / -0.9 | - / - | yes |
| 2022-11-09 | SOLUSDT | [Binance abandons its rescue of FTX](https://www.axios.com/2022/11/09/binance-walks-away-ftx) | -14.8 / +6.5 | +5.5 / +5.1 | yes |
| 2022-12-20 | EURJPY | [Bank of Japan unexpectedly widens its yield band](https://www.axios.com/2022/12/20/what-the-bank-japans-surprise-means-for-the-world) | -4.3 / -0.5 | - / - | yes |
| 2023-06-05 | BNBUSDT | [SEC sues Binance and its founder](https://www.sec.gov/news/press-release/2023-101) | -7.9 / +1.2 | +2.3 / +1.5 | yes |
| 2023-09-06 | EURPLN | [Polish central bank cuts rates by 0.75 points instead of the expected 0.25](https://notesfrompoland.com/2023/09/06/polish-central-bank-surprises-market-with-larger-than-expected-interest-rate-cut/) | +0.8 / +5.1 | - / - | yes |
| 2024-03-21 | EURCHF | [Swiss National Bank cuts rates unexpectedly](https://www.cnbc.com/2024/03/21/switzerland-becomes-first-major-economy-to-cut-interest-rates-in-surprise-move.html) | +4.1 / -1.8 | - / - | yes |
| 2024-06-09 | EURUSD | [French president calls a snap election](https://www.euronews.com/2024/06/10/euro-slumps-after-macron-calls-election-and-far-right-surges-in-europe) | -4.3 | - | yes |
| 2024-08-05 | EURJPY | [Yen carry trades unwind and the Nikkei has its worst day since 1987](https://www.bis.org/publ/bisbull90.pdf) | -8.8 / +3.3 | - / - | yes |
| 2024-11-06 | EURUSD | [Donald Trump wins the US presidential election](https://www.euronews.com/business/2024/11/06/stocks-rally-and-euro-tumbles-as-trump-declares-victory-in-the-us-election) | -6.1 / +3.2 | - / - | yes |
| 2025-04-02 | EURUSD | [US announces broad tariffs](https://www.euronews.com/2025/04/03/euro-surges-toward-five-month-high-after-trump-liberation-day-speech) | +0.2 / +5.5 | - / - | yes |
| 2025-10-10 | BTCUSDT | [Record crypto liquidations after a US tariff threat against China](https://www.theblock.co/post/374266) | -5.2 / -1.2 | +3.1 / +1.8 | yes |

## Both detectors, crypto only

| Detector | Events flagged | Ordinary days flagged | Alerts per week |
|---|---|---|---|
| Robust z-score, limit ±3.5 | 80% (8 of 10; 95% interval 49% to 94%) | 8% (4 of 50; 95% interval 3% to 19%) | 1.4 |
| Mahalanobis, limit 4.23 | 80% (8 of 10; 95% interval 49% to 94%) | 6% (3 of 50; 95% interval 2% to 16%) | 1.7 |
| Mahalanobis, same number of alerts (limit 4.48) | 80% (8 of 10; 95% interval 49% to 94%) | 4% (2 of 50; 95% interval 1% to 13%) | 1.4 |

| Date | Instrument | Event | Distance | Baseline | Mahalanobis | Mahalanobis, same alerts |
|---|---|---|---|---|---|---|
| 2020-12-22 | XRPUSDT | SEC sues Ripple over unregistered XRP sales | 4.2 / 12.4 | yes | yes | yes |
| 2021-02-08 | BTCUSDT | Tesla discloses a $1.5 billion bitcoin purchase | 4.8 / 1.7 | yes | yes | yes |
| 2021-05-19 | BTCUSDT | Sell-off after Chinese industry bodies warn against crypto services | 6.8 / 6.3 | yes | yes | yes |
| 2021-09-07 | BTCUSDT | El Salvador adopts bitcoin as legal tender | 8.4 / 1.7 | yes | yes | yes |
| 2022-06-13 | ETHUSDT | Crypto lender Celsius freezes withdrawals | 5.0 / 3.8 | yes | yes | yes |
| 2022-09-15 | ETHUSDT | Ethereum completes the Merge to proof of stake | 3.5 / 0.9 | **no** | **no** | **no** |
| 2022-11-09 | SOLUSDT | Binance abandons its rescue of FTX | 15.1 / 9.7 | yes | yes | yes |
| 2023-06-05 | BNBUSDT | SEC sues Binance and its founder | 8.5 / 2.0 | yes | yes | yes |
| 2024-01-10 | BTCUSDT | SEC approves spot bitcoin ETFs | 2.3 / 2.2 | **no** | **no** | **no** |
| 2025-10-10 | BTCUSDT | Record crypto liquidations after a US tariff threat against China | 6.8 / 2.8 | yes | yes | yes |
