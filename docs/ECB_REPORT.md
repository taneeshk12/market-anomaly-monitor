# Do markets move more when the ECB decides on interest rates?

An event study of 55 scheduled ECB monetary policy decisions, 2020 to 2026, in 7 euro exchange rates and 5 crypto
pairs. It describes associations, not causes, and nothing in it is trading advice.

This report explains the study from start to finish. The record of what was decided when, with every table, is the
study log [ECB_STUDY.md](ECB_STUDY.md): each method there was committed to git before its results were computed.
Code: [analysis/](../analysis/). Rerun everything with `make surprises hourly study`. Each method explained with small
examples: [ECB_METHODS_EXPLAINED.md](ECB_METHODS_EXPLAINED.md).

## 1. Executive summary

- **No reliable effect.** In the main analysis, fixed before any result, 0 of 17 comparisons are significant after
  correcting for the number of tests. Neither the euro rates nor the crypto pairs moved measurably more on decision
  days, and crypto volume was not measurably higher.
- **The robustness checks agree.** Five other event windows (0 of 60 significant) and a comparison of each decision
  with its own recent days (0 of 17) find nothing either.
- **The main expectation leans the right way, but not enough.** EUR/USD, named in advance as the main test, moves
  1.06× usual against all ordinary days and 1.24× against its own recent days (p 0.013 before and 0.23 after
  correction). The 95% intervals, 0.72× to 1.34× and 0.81× to 1.45×, include "no difference".
- **Surprise size (exploratory, 47 decisions).** Using the ECB's own surprise data (EA-MPD), bigger interest-rate
  surprises went with bigger EUR/CHF moves (ρ +0.42, 1 of 17 tests after correction), but the result fails both
  checks fixed in advance. EUR/USD shows no relation. A lead, not a finding.
- **Daily data misses most of the reaction.** The ECB's intraday EUR/USD reaction and our daily EUR/USD move barely
  agree (ρ +0.15), which explains much of the null result.
- **Hourly crypto (exploratory).** In the announcement hours (13:00 to 16:00 Frankfurt time), crypto range and
  turnover were 1.06× to 1.18× of other Thursdays for all five coins, while the morning hours were about 1.0×. None of
  the 10 tests passes the correction, and the coins move together, so this is a consistent lean, not a finding.
- **The limit is the sample.** 55 decisions can only reveal effects of about 1.5× or more. Smaller effects can exist
  and stay invisible here; daily data also dilutes reactions that fade within hours.

## 2. Research question

Are absolute price moves, and crypto trading volume, larger on the days of scheduled ECB monetary policy decisions than
on other days? One-sided: the question is whether they are **larger**.

## 3. Background and motivation

On a decision day the ECB publishes its interest rates in the early afternoon and explains them at a press conference
at 14:45 CET. New information should move prices, above all the euro. But most decisions are expected: markets price
them in beforehand, and only the surprise part should move prices. This study measures the day-level reaction that is
visible in public daily data, without knowing what was expected.

## 4. Data

| Data | Instruments | Period | One observation |
|---|---|---|---|
| ECB euro reference rates | EUR/USD, GBP, JPY, CHF, CNY, SEK, PLN | 2020-01-02 to 2026-12-14 | one fixing at about 14:15 CET per TARGET working day |
| Binance spot, hourly (study only) | same five pairs | November 2019 to November 2026 | high, low, quote volume of one UTC hour |
| Binance spot, daily | BTC, ETH, BNB, XRP, SOL against USDT | 2020-01-01 (SOL 2020-08-11) to 2026-12-14 | open, high, low, close, volume of one UTC day |
| ECB decision dates | 55 scheduled decisions | 23 January 2020 to 29 October 2026 | date and press release link |
| ECB surprise data (EA-MPD), source: ECB | 3-month and 1-month OIS change, EUR/USD and EUR/GBP change | 47 of the 55 decisions (up to 30 October 2025) | change in the announcement window (minutes) |
| Federal Reserve FOMC calendars | rate announcement dates | 2020 to 2026 | date |

Sources and licences: [DATA_SOURCES.md](DATA_SOURCES.md). EA-MPD: Altavilla, Brugnolini, Gürkaynak, Motto and Ragusa
(2019), "Measuring Euro Area Monetary Policy", *Journal of Monetary Economics* 108; we use absolute values and ranks
of its published changes. ECB rates are reference rates for information, not trading
prices. The loading pipeline checks the data before it is stored: the ECB days are compared with an independently
calculated TARGET calendar, Binance files with their published checksums, and prices must be positive with
high ≥ low.

## 5. Event selection

All scheduled monetary policy decisions with a "Monetary policy decisions" press release on the ECB's yearly lists,
from 2020: 55 dates, all Thursdays, each with its link in
[analysis/ecb_decision_days.csv](../analysis/ecb_decision_days.csv). The unscheduled evening announcement of
18 March 2020 (pandemic purchase programme) is left out, because it is a different kind of event. The list was fixed
before any result.

## 6. Variables

| Variable | Definition | Unit |
|---|---|---|
| FX move | \|ln(fixing on the next TARGET day / fixing on the previous TARGET day)\|, a 2-fixing window around the day | % |
| Crypto move | \|ln(close / previous close)\|, one UTC day; a missing day is never bridged | % |
| Crypto volume | ln(volume / median volume of the 30 days before); only earlier days | log ratio, 0 = usual, +0.69 = double |
| Effect (moves) | median on decision days / median on ordinary days | ratio, 1× = no difference |
| Effect (volume) | median on decision days − median on ordinary days | log ratio |

**Why 2 fixings for FX:** the ECB fixes its rates at about 14:15 CET, roughly when the decision comes out, so the
decision-day fixing may contain only part of the reaction. The window from the day before to the day after contains
all of it.

## 7. Event windows

A window (−a, +b) measures the move from the price at day −a−1 to the price at day +b. The main analysis uses (0, +1)
for FX and (0, 0) for crypto. Exploratory windows: (−1, +1), (−1, +2), (−2, +2), (−3, +3), (−5, +5). FX counts TARGET
days, crypto calendar days. Wider windows catch slower reactions, but also more unrelated news, and they do not add
decisions: there are still 55. Windows of one instrument overlap, so they are not independent confirmations.

![Effect by event window for all 12 instruments, with 95% intervals; all intervals include 1×](images/ecb/windows.png)

## 8. Statistical method

**Test.** A one-sided Monte Carlo test against a reference distribution: draw as many ordinary days as there are
decision days, 10,000 times, and count how often their median is at least the decision-day median. Ordinary days are
all days more than 2 days away from a decision. (The study log first called this a permutation test; it is not one,
because labels are never shuffled.)

**Matched comparison.** Each decision against its own reference days, 35 to 6 days before it: weekdays only for
crypto, and for FX only 2-calendar-day windows like the Thursday decisions. Abnormal value: ln((event + c) /
(median of its reference + c)), with c the instrument's smallest non-zero move, because rounded prices sometimes do
not move at all. The test replaces each event value with one of its own reference values, 10,000 times.

**Intervals.** Percentile bootstrap: resample with replacement, 10,000 times, and take the middle 95% of the
resulting medians or effects. A block bootstrap (runs of 12 to 13 consecutive days) checks the ordinary-day intervals.

**Many tests.** Each analysis is a family: the 17 main tests, the 60 window tests, the 17 matched tests. Holm keeps the
chance of any false finding in a family at 5% and decides. Benjamini–Hochberg, which keeps the expected share of false
findings at 5%, is reported next to it. The choice was fixed before the results.

**Seeds.** 20261215 for the tests, 20261216 for the intervals, 20261213 for the earlier label draws. Every number can
be reproduced with `make study`.

## 9. Data-quality checks

| Check | How | Result |
|---|---|---|
| FX days follow the TARGET calendar | dbt test against an independently calculated calendar | 0 differences |
| No duplicate days | uniqueness tests in dbt and primary keys | pass |
| Positive prices, high ≥ low | database checks | pass |
| Crypto gaps are not bridged | windows skip a missing day; unit test | pass |
| Volume baseline uses only earlier days | unit test | pass |
| Ordinary windows never overlap a decision window | unit test | pass |
| Moves of exactly 0 | counted before the matched analysis | up to 31 per instrument, 4 on decision days; rule in section 8 |
| Weekday effects | median by weekday | crypto Saturday volume 0.55 below usual in log terms, moves 0.6% vs 1.6% |
| Same results after every change | the 34 main rows compared before and after each stage | identical |

## 10. Results

![Moves on decision days and ordinary days for EUR/USD and BTC/USDT: the distributions nearly overlap](images/ecb/distributions_moves.png)

**Main analysis, moves (selection):**

| Instrument | Decision-day median | Ordinary median | Effect | 95% interval | p | p after Holm |
|---|--:|--:|--:|--:|--:|--:|
| EUR/USD (main) | 0.39% | 0.37% | 1.06× | 0.72× to 1.34× | 0.36 | 1.00 |
| EUR/GBP (lowest p) | 0.39% | 0.27% | 1.45× | 0.98× to 1.92× | 0.007 | 0.12 |
| BTC/USDT | 1.26% | 1.37% | 0.92× | 0.75× to 1.33× | 0.66 | 1.00 |

All 17 rows: [ECB_STUDY.md](ECB_STUDY.md#results).

![p-values of the 17 main tests before and after Holm correction; none ends below 0.05](images/ecb/p_values.png)

**Crypto volume:** median differences between −0.00 and +0.06 in log terms, none significant.

![Crypto relative volume on decision days and ordinary days](images/ecb/distributions_volume.png)

## 11. Robustness checks

| Check | Result |
|---|---|
| Thursdays only (removes the FX window-length bias) | 0 of 17; EUR/USD 1.03× |
| Five other windows | 0 of 60 after Holm; EUR/USD 1.01× to 1.06× in every window |
| Each decision against its own recent days | 0 of 17; EUR/USD 1.24× (p 0.013, 0.23 after Holm) |
| Benjamini–Hochberg instead of Holm | nothing below 5% in any family |
| 100,000 instead of 10,000 draws | p-values change by at most 0.015 |
| Block bootstrap for ordinary days | intervals 1.3 to 2.0 times wider than with independent days |
| Surprise size (EA-MPD, 3-month OIS), 47 decisions | 1 of 17 after Holm: EUR/CHF ρ +0.42 (Holm 0.044; 100,000 draws: about 0.031) |
| Same with the 1-month surprise | 0 of 17; EUR/CHF ρ +0.08 |
| Same without the 10 decisions next to a Fed announcement | 0 of 17; EUR/CHF ρ +0.45, Holm 0.058 |
| Hourly crypto, 13:00–16:00 Frankfurt, vs other Thursdays | 0 of 10 after Holm; all effects 1.06× to 1.18× (BTC range 1.18×, p 0.015, Holm 0.15) |
| Placebo: same days 09:00–12:00 | 0 of 10; effects 0.92× to 1.10× |
| Our daily move against the ECB's intraday reaction | EUR/USD ρ +0.15 (−0.16 to +0.42); EUR/GBP ρ +0.43 |

![Effect sizes with 95% intervals, against all ordinary days and against each decision's own recent days](images/ecb/effects.png)

![Median moves on the days around the decisions, compared with ordinary days](images/ecb/event_time.png)

![Surprise size against move size for EUR/CHF and EUR/USD, one dot per decision](images/ecb/surprise.png)

![Hourly crypto range and turnover on decision Thursdays, announcement hours against the morning placebo](images/ecb/hourly.png)

The days around the decisions mostly stay inside the range of ordinary days. The low BTC values at days −5 and +2 are
Saturdays, not ECB effects.

## 12. Limitations

- **Small sample.** 55 decisions; only effects of about 1.5× or more could have been found.
- **Surprise measure only for 47 decisions.** The main comparisons mix expected and surprising decisions. The
  surprise analysis (EA-MPD, source: ECB) covers decisions up to October 2025; the 8 later ones have no data yet.
- **Daily data.** A reaction that fades within hours leaves little trace in a day. Hourly data was used for crypto
  only; no free hourly FX source with a suitable licence was found.
- **Different clocks.** FX fixings are at 14:15 CET, crypto days end at midnight UTC; their results cannot be compared
  directly.
- **Other news.** Thursdays also bring other data (for example US weekly figures), and some decisions were close to US
  Federal Reserve decisions. Fed decisions are handled in the surprise analysis only, by leaving out the 10 covered
  decisions next to one; US CPI release dates could not be obtained from the official source (automated access
  refused), so they are not controlled.
- **Dependent instruments.** The 7 FX rates share the euro, and the crypto pairs move together, so their tests are not
  independent.
- **One period, one exchange.** 2020 to 2026, crypto from Binance only, instruments chosen by hand.
- **Exploratory analyses after the main result.** They were each fixed before their own results, but chosen after
  the main result was known; their leads need new data.

## 13. Interpretation

Moving day-level prices on decision days look like moves on other days. The most plausible reasons are that most
decisions were expected, and that daily data is too coarse for a reaction that happens in minutes. The EUR/USD lean
(1.24× against its own recent days) and the EUR/GBP value (1.45×) are consistent with a small effect, but also with
chance; a study of 55 days cannot tell them apart. Crypto moved slightly less on decision days in the main analysis (0.88× to
0.99×) and against its own recent weekdays (0.77× to 0.85×), while the wider windows are mixed (BTC/USDT up to 1.21×).
The study only tested for larger moves, so this is an observation, not a result.

## 14. Conclusion

With public daily data, ECB rate decisions from 2020 to 2026 show no measurable association with larger moves in euro
exchange rates or crypto prices, or with higher crypto volume. The study can rule out large effects only: effects
below about 1.5× remain possible.

## 15. Future research

1. **Surprises: done for 47 decisions** (section 11). Next: test EUR/CHF again, fixed in advance, once the ECB
   updates EA-MPD with the decisions after October 2025.
2. **Intraday crypto: done** (section 11). Next: one pooled crypto measure in the same hours, fixed in advance,
   tested on decisions after November 2026. Hourly FX would need a licensed source.
3. **Controls.** Fed decisions are used (section 11); US CPI release dates are still missing.
4. **The two leads are pre-registered for new decisions** (EUR/CHF surprise, pooled crypto range; see the study
   log, "Prospective tests"). No more re-testing on the old data. **New questions, fixed in advance:** whether crypto moves less on decision days (two-sided), and EUR/USD and EUR/GBP
   on decisions after 2026.
