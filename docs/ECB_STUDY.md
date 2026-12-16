# Do markets move more on ECB rate-decision days?

A short study of the data this project already collects. It asks whether the size of price moves and trading volume
differ on the days of scheduled ECB monetary policy decisions from other days. It can show an **association, not a
cause**: other news on the same days is not removed, and nothing here measures whether a decision was a surprise.
This is not trading advice.

## Method (written and committed before any result was computed)

**Event days.** The 55 scheduled monetary policy decisions from 23 January 2020 to 29 October 2026, all Thursdays,
each with its ECB press release ([analysis/ecb_decision_days.csv](../analysis/ecb_decision_days.csv), from the ECB's
yearly lists of monetary policy decisions, read on 15 December 2026). The unscheduled evening announcement of
18 March 2020 (PEPP) is left out, because it is a different kind of event. December 2026 has not happened yet.

**FX (7 euro reference rates).** The ECB fixes the reference rates at about 14:15 CET, about when the decision is
published, so the fixing on the decision day may contain only part of the reaction. The measure therefore spans two
TARGET days: the absolute log change from the fixing on the TARGET day before to the fixing on the TARGET day after.
Ordinary windows are built the same way around every other TARGET day.

**Crypto (5 Binance USDT pairs).** The decision falls inside the UTC day, so the measure is the absolute log return of
that day (close to previous close), and the volume of that day as the log of its ratio to the median of the 30 days
before (only earlier days, as in the detector).

**Ordinary days.** All other days in the data, except days within 2 days of a decision, so that ordinary windows do
not overlap event windows. As a check on weekday effects, the same comparison is repeated with Thursdays only.

**Comparison.** For each instrument: the median of the measure on event days divided by its median on ordinary days
(volume: the difference of the medians). The p-value comes from a permutation test: draw as many ordinary days as
there are event days, 10,000 times (seed 20261215), and count how often their median is at least as high as the
event-day median. The question is one-sided: are moves or volumes **larger** on decision days?

**Many tests.** 12 return tests and 5 volume tests. They are corrected together with the Holm method at 5%. EUR/USD
is named in advance as the main expectation, because the euro is the direct subject of the decision.

**Known limits, before seeing results.** 55 events is a small sample. The 7 FX rates all share the euro, so their
tests are not independent; the same holds for the crypto pairs among themselves. FX and crypto use different windows
and cannot be compared with each other. Thursdays also carry other news (for example US weekly data), and some
decisions were close to US Federal Reserve decisions.

## Additions to the method (written and committed on 2026-12-16, before computing them)

The method above stays the main, confirmatory analysis, and its 17 results must not change. Everything in this
section was added after its results were known, so it is **exploratory**: a low p-value here is a lead for future
data, not a finding.

**Correction of a name.** The method above calls the test a permutation test. It is not one: a permutation test
would shuffle the labels of all days. The test draws random sets of ordinary days, the same size as the event set,
and asks how often their median reaches the event median. The right name is a **Monte Carlo test against a reference
distribution of ordinary days**. The calculation and its results are unchanged.

**A known bias in the FX windows.** Every decision is on a Thursday, so its window runs from the Wednesday to the
Friday fixing: 2 calendar days. Ordinary windows centred on a Monday run from Friday to Tuesday (4 calendar days), and
longer around holidays. Longer windows have larger moves, so the comparison with all ordinary days is biased
**against** finding an effect. The Thursday check has windows of the same length and is the fairer FX comparison.

**A. Confidence intervals.** For every comparison: a 95% interval for the decision-day median, for the ordinary
median, and for the effect (ratio of medians for moves, difference of medians for volume). Method: percentile
bootstrap. The decision days are resampled with replacement (they are 5 to 7 weeks apart, so close to independent),
the ordinary days likewise and separately, 10,000 times with seed 20261216, and the 2.5% and 97.5% points of the
results form the interval. Its weakness: ordinary days are not independent (calm and turbulent periods come in
waves), so their interval is too narrow. It is the smaller part of the uncertainty, because there are 30 to 40 times
more ordinary days than decision days. Stage 3 adds a comparison that handles this directly.

**B. Other event windows (moves only, 12 instruments).** Day 0 is the decision day. A window (−a, +b) measures the
absolute log change from the price at day −a−1 to the price at day +b, so it contains the reaction from the start of
day −a to the end of day +b. For crypto a day is a UTC day and prices are daily closes; for FX the steps are TARGET
days and prices are the 14:15 CET fixings, so day 0 is the decision-day fixing. The windows: (−1, +1), (−1, +2),
(−2, +2), (−3, +3), (−5, +5). The baselines above are (0, +1) for FX and (0, 0) for crypto. An ordinary day t counts
only if its window does not overlap any decision window. The same Monte Carlo test (10,000 draws, seed 20261215) and
the intervals of A are used. These 5 × 12 = 60 tests form one family, Holm-corrected at 5% within it. Wider windows
also contain more unrelated news, and they do not add decisions: there are still 55. Windows of one instrument
overlap one another, so their results are not independent confirmations of each other.

## Results

Generated by `python -m analysis.ecb_study` from the data of 2020-01-02 to 2026-12-14. Volume is the log of the ratio to the 30-day median: +0.69 means double, 0 means usual. Effect for moves: median on decision days divided by median on ordinary days. **Bold**: below 5% after the Holm correction.

### All ordinary days

| Instrument | Measure | Decision days | Ordinary days | Median on decision days | Median on ordinary days | Effect | p | p after Holm |
|---|---|--:|--:|--:|--:|--:|--:|--:|
| BNBUSDT | daily move | 55 | 2264 | 1.55% | 1.57% | 0.99× | 0.5165 | 1.0000 |
| BTCUSDT | daily move | 55 | 2264 | 1.26% | 1.37% | 0.92× | 0.6556 | 1.0000 |
| ETHUSDT | daily move | 55 | 2264 | 1.72% | 1.96% | 0.88× | 0.7168 | 1.0000 |
| EURCHF | 2-day move | 55 | 1565 | 0.27% | 0.24% | 1.10× | 0.2366 | 1.0000 |
| EURCNY | 2-day move | 55 | 1565 | 0.31% | 0.33% | 0.92× | 0.6856 | 1.0000 |
| EURGBP | 2-day move | 55 | 1565 | 0.39% | 0.27% | 1.45× | 0.0070 | 0.1190 |
| EURJPY | 2-day move | 55 | 1565 | 0.47% | 0.43% | 1.09× | 0.3219 | 1.0000 |
| EURPLN | 2-day move | 55 | 1565 | 0.20% | 0.26% | 0.76× | 0.9328 | 1.0000 |
| EURSEK | 2-day move | 55 | 1565 | 0.28% | 0.32% | 0.86× | 0.7867 | 1.0000 |
| EURUSD (main) | 2-day move | 55 | 1565 | 0.39% | 0.37% | 1.06× | 0.3604 | 1.0000 |
| SOLUSDT | daily move | 50 | 2066 | 2.71% | 2.93% | 0.93× | 0.6596 | 1.0000 |
| XRPUSDT | daily move | 55 | 2264 | 1.73% | 1.97% | 0.88× | 0.7723 | 1.0000 |
| BNBUSDT | volume | 54 | 2240 | -0.03 | -0.04 | +0.01 | 0.4297 | 1.0000 |
| BTCUSDT | volume | 54 | 2240 | +0.04 | -0.02 | +0.06 | 0.1680 | 1.0000 |
| ETHUSDT | volume | 54 | 2240 | +0.01 | -0.02 | +0.03 | 0.3663 | 1.0000 |
| SOLUSDT | volume | 50 | 2039 | -0.03 | -0.04 | +0.00 | 0.4759 | 1.0000 |
| XRPUSDT | volume | 54 | 2240 | -0.03 | -0.03 | -0.00 | 0.4855 | 1.0000 |

### Check: Thursdays only

| Instrument | Measure | Decision days | Ordinary days | Median on decision days | Median on ordinary days | Effect | p | p after Holm |
|---|---|--:|--:|--:|--:|--:|--:|--:|
| BNBUSDT | daily move | 55 | 308 | 1.55% | 1.86% | 0.84× | 0.8538 | 1.0000 |
| BTCUSDT | daily move | 55 | 308 | 1.26% | 1.78% | 0.71× | 0.9528 | 1.0000 |
| ETHUSDT | daily move | 55 | 308 | 1.72% | 2.30% | 0.75× | 0.9527 | 1.0000 |
| EURCHF | 2-day move | 55 | 303 | 0.27% | 0.25% | 1.09× | 0.2929 | 1.0000 |
| EURCNY | 2-day move | 55 | 303 | 0.31% | 0.34% | 0.91× | 0.6702 | 1.0000 |
| EURGBP | 2-day move | 55 | 303 | 0.39% | 0.27% | 1.44× | 0.0091 | 0.1547 |
| EURJPY | 2-day move | 55 | 303 | 0.47% | 0.41% | 1.14× | 0.2443 | 1.0000 |
| EURPLN | 2-day move | 55 | 303 | 0.20% | 0.27% | 0.72× | 0.9792 | 1.0000 |
| EURSEK | 2-day move | 55 | 303 | 0.28% | 0.37% | 0.75× | 0.9136 | 1.0000 |
| EURUSD (main) | 2-day move | 55 | 303 | 0.39% | 0.38% | 1.03× | 0.4167 | 1.0000 |
| SOLUSDT | daily move | 50 | 281 | 2.71% | 3.19% | 0.85× | 0.8405 | 1.0000 |
| XRPUSDT | daily move | 55 | 308 | 1.73% | 2.39% | 0.72× | 0.9866 | 1.0000 |
| BNBUSDT | volume | 54 | 304 | -0.03 | +0.06 | -0.09 | 0.8426 | 1.0000 |
| BTCUSDT | volume | 54 | 304 | +0.04 | +0.07 | -0.03 | 0.6544 | 1.0000 |
| ETHUSDT | volume | 54 | 304 | +0.01 | +0.08 | -0.07 | 0.8284 | 1.0000 |
| SOLUSDT | volume | 50 | 277 | -0.03 | +0.05 | -0.08 | 0.8679 | 1.0000 |
| XRPUSDT | volume | 54 | 304 | -0.03 | +0.05 | -0.08 | 0.8709 | 1.0000 |

### Summary

0 of 17 comparisons are below 5% after the Holm correction.

## Discussion (written after the results)

**No difference was found.** None of the 17 comparisons is below 5% after the correction, the main one (EUR/USD)
included, and the Thursday check gives the same picture. On the decision days of 2020 to 2026, neither the euro
reference rates nor the crypto pairs moved measurably more, and crypto volume was not measurably higher.

**This does not show that decisions have no effect.** Added after the results, so not part of the fixed method: with
55 days, how large would an effect have to be for this test to find it? Multiplying the decision-day values until the
corrected limit is passed gives a decision-day median of about 1.5× the ordinary median for EUR/USD, 1.6× for EUR/GBP
and 1.7× for BTC/USDT. Smaller effects can exist and stay invisible here. Daily data is also coarse: a reaction that
reverses within hours leaves little trace in a 2-day window.

**EUR/GBP was closest** (1.45×, p 0.007 before the correction, 0.12 after; Thursdays only 1.44×). It is one of 17
tests, so a value this low is not surprising by chance. A possible reason, not tested here: the Bank of England also
announces its decisions on Thursdays.

**Crypto moved less on decision days than on other Thursdays** (for example BTC/USDT 0.71×). The method asked only
whether decision days move more, so this was not tested and is not a finding.
