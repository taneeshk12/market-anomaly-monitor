# Do markets move more on ECB rate-decision days?

A short study of the data this project already collects. It asks whether the size of price moves and trading volume
differ on the days of scheduled ECB monetary policy decisions from other days. It can show an **association, not a
cause**: other news on the same days is not removed, and nothing here measures whether a decision was a surprise.
This is not trading advice.

This file is the study log. The readable report with charts is [ECB_REPORT.md](ECB_REPORT.md).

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

## Stage 3 additions to the method (written and committed on 2026-12-16, before computing them)

Also exploratory. The main analysis and its 17 results stay as they are.

**A. Matched comparison: each decision against its own recent days.** Calm and turbulent periods come in waves, so
comparing decision days with all ordinary days since 2020 mixes periods. Here each decision day d is compared only
with its own reference days: the days from d−35 to d−6 (calendar days), all before the decision, so no reaction to
it can leak in, and further than 5 days from it. Each event gets an abnormal value:

- moves: ln(event move / median of its reference moves); 0 means as usual, +0.41 means 1.5×;
- crypto volume: event value − median of its reference values (both already logs).

*Amendment, committed before any result, after checking the data:* published prices are rounded, so some moves are
exactly 0 (for example EUR/CHF 31 times; 4 of them on decision days, for EUR/CNY, EUR/JPY, EUR/PLN and XRP/USDT).
The logarithm of 0 does not exist. Therefore c, the instrument's smallest non-zero move over the whole period (about
its rounding step), is added to both sides: ln((x + c) / (m + c)). c is far below a typical move, so ordinary values
barely change.

Like with like: FX reference days are only days whose 2-fixing window spans exactly 2 calendar days (no weekend or
holiday inside), as for the Thursday decisions. Crypto reference days are Monday to Friday, because weekend volume is
lower. The measures are those of the main analysis: FX (0, +1), crypto (0, 0) and crypto volume.

Test: under "no effect", the decision day is just one more day of its own period. So, 10,000 times (seed 20261215),
each event value is replaced by one of its own reference values, drawn at random, and the median of the 55
abnormal values is computed. The p-value is the share of draws at least as high as the real median (one-sided). The
95% interval: percentile bootstrap over the 55 events (seed 20261216). Because whole events are resampled, the
dependence between days inside a period does not make it too narrow. Reported as a ratio for moves. An event with
fewer than 10 reference days is left out and counted. The 17 tests form one family.

**B. Two corrections side by side.** Holm keeps the chance of **any** false finding in a family at 5% (family-wise
error rate) and stays the rule that decides. Benjamini–Hochberg keeps the expected **share** of false findings among
the findings at 5% (false discovery rate); it is less strict and is reported next to Holm for every family, not used
to decide.

**C. Number of draws.** Configurable (`--draws`), default 10,000, so the main results stay reproducible. Each p-value
has a Monte Carlo error of about √(p(1−p)/draws): with 10,000 draws at most 0.005. One check run with 100,000 draws
compares the main p-values. More draws make a p-value more precise; they add no decisions and no power.

**D. Block bootstrap, side check only.** The interval for the ordinary-day median assumes independent days. As a
check, it is recomputed with a moving block bootstrap: blocks of consecutive ordinary days, length n^(1/3) rounded
(about 12 to 13 for 1,500 to 2,300 days, a common rule), so short-range dependence stays inside the blocks. Reported:
how much wider the interval gets. It does not change any p-value.

## Stage 4 additions to the method (written and committed on 2026-12-16, before computing them)

Exploratory. The main analysis, its 17 results and all earlier additions stay as they are.

**Why.** Markets react to the part of a decision they did not expect, not to the decision itself. A rate cut that
everyone priced in is not news. The comparisons above treat every decision day alike; here each decision gets a
measure of its surprise, and the question is whether bigger surprises go with bigger moves.

**Data: the Euro Area Monetary Policy Event-Study Database (EA-MPD).** Altavilla, Brugnolini, Gürkaynak, Motto and
Ragusa (2019), "Measuring Euro Area Monetary Policy", *Journal of Monetary Economics* 108, 162–179; published by the
ECB at https://www.ecb.europa.eu/pub/pdf/annex/Dataset_EA-MPD.xlsx (version of 4 November 2025, SHA-256
`f417fb861a305e3cbb871a7571c4899ba6bca003d9e087024d2f3f0744426cef`). It holds the change of market rates and prices
in tight intraday windows around each ECB announcement. Source: ECB. The file is not stored in this repository;
`make surprises` downloads it to `data/external/` and stops if the checksum differs (the ECB updates the file, so a
new version must be checked and the hash changed on purpose). We modify the data: we take absolute values and ranks
of the published changes.

Coverage: 47 of the 55 decisions. The 8 decisions from 2025-12-18 on are after the last update and are left out of
this addition only.

**Surprise measure, fixed before looking at any relation:** the change of the 3-month OIS rate (`OIS_3M`, basis
points) in the "Monetary Event Window" sheet (press release and press conference together). Positive = rates rose =
more hawkish than expected. Check: the 1-month rate (`OIS_1M`), reported, not used to decide.

**A. Surprise size and move size.** For each of the 17 measures of the main analysis (same definitions, same
windows): Spearman rank correlation ρ between |surprise| and the decision-day value over the covered decisions.
One-sided (bigger surprise, bigger move or volume). p-value: 10,000 random shuffles of the surprises across the
decisions (seed 20261215), share of shuffles with ρ at least as high. 95% interval: percentile bootstrap over
decisions (seed 20261216). The 17 tests form one family, Holm decides, BH reported. The same family with `OIS_1M`
is the check.

**B. Check of our measure.** EA-MPD also gives the EUR/USD and EUR/GBP change in the event window. Spearman ρ
between its absolute value and our daily move of the same pair. This tests whether our daily data catches the
reaction, not a market hypothesis; no p-value is used to decide.

**C. One control: US Federal Reserve decisions.** The FOMC announces at 14:00 New York time, after the 14:15 CET
euro fixing of the same day. A Fed announcement on the day before an ECB decision or on its day therefore falls
inside the FX window (0, +1) and could explain a move. Dates from the official Fed calendars
(https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm and the historical page for 2020, including the
unscheduled meetings of 3 and 15 March 2020), stored in `analysis/fomc_announcement_days.csv`. Check: A is
recomputed without the decisions that have a Fed announcement inside their window, and the count is reported.
With 47 or fewer decisions, a regression with controls would be weak; leaving them out is simpler and states its
assumption openly.

**Not done, and why.** US inflation (CPI) release days were planned as a second control. The official BLS schedule
refused automated access (HTTP 403), and dates typed in from memory would break rule 1, so this control is left out.

**What this can and cannot show.** A correlation between surprise and move is an association. It is closer to a
cause than the earlier comparisons, because the surprise is measured in a window of minutes around the announcement,
but other news inside our daily window can still drive both. With about 47 decisions, a one-sided test at 5% needs
ρ of about 0.24 before correction, and clearly more after Holm over 17 tests; a weak relation can stay invisible.

## Stage 5 additions to the method (written and committed on 2026-12-16, before computing them)

Exploratory. All earlier analyses stay as they are.

**Why.** Daily data mixes the ECB reaction with everything else of the day; Stage 4 showed that for EUR/USD the daily
move and the ECB's own intraday reaction barely agree. Hourly data can look at the hours of the announcement itself.

**Data.** Binance spot hourly klines (`1h`), same archive, licence and checksum check as the daily data
(https://data.binance.vision, monthly files with published SHA-256), for BTC, ETH, BNB, XRP and SOL against USDT,
November 2019 to November 2026. Downloaded by `python -m analysis.hourly` to `data/raw/binance_1h/` (not committed,
like all raw data). Used only by this analysis; the daily pipeline and warehouse are not changed. No hourly FX data
is used: there is no free source with a licence that allows it, so this stage covers crypto only.

**Event window: 13:00 to 16:00 Frankfurt time** (three hourly bars, 13:00, 14:00 and 15:00 local time, converted to
UTC with the Frankfurt time zone). The ECB's announcement and press conference fall inside in both periods: until
June 2022 the press release came at 13:45 and the conference ended about 15:45; from July 2022 at 14:15 and about
16:00 (the event windows of EA-MPD, notes sheet). *Change from the earlier proposal (14:00 to 16:00), made before
computing:* 14:00 would miss the 13:45 press release of 2020 to mid-2022.

**Measures, per instrument and Thursday:**
- range: ln(highest high / lowest low) over the three bars. It catches a reaction in either direction, also one that
  reverses within the window.
- turnover: total quote volume (USDT) over the three bars.

**Like with like.** Crypto turnover and volatility change strongly from 2020 to 2026. Each Thursday's value is
therefore scaled by its own recent past: abnormal value = ln(value / median of the same measure in the same hours on
the 8 previous Thursdays that are not decision days). 0 = as usual, +0.41 = 1.5×. A Thursday needs all three bars
and at least 8 complete previous Thursdays, else it is left out and counted (Binance has rare outage hours).

**Test.** Abnormal values on decision Thursdays against all other Thursdays, with the Monte Carlo reference test of
the main analysis (one-sided: decision days higher; 10,000 draws, seed 20261215). Effect: decision-day median minus
other-Thursday median, shown as a ratio; percentile bootstrap interval (seed 20261216). 10 tests (5 instruments × 2
measures) form one family; Holm decides, BH reported.

**Placebo, same method:** 09:00 to 12:00 Frankfurt time on the same days, before any ECB announcement. If the
decision-day hours are unusual and the morning hours are not, that points at the announcement; if both are unusual,
something else about those days is.

**What this can and cannot show.** Association in time, not cause. Other news can fall in the same hours (US data
at 14:30 Frankfurt time, for example weekly jobless claims on Thursdays, falls in the window on both decision and
ordinary Thursdays). The window length and hours are fixed here and will not be changed after the results.

## Prospective tests of the two leads (written and committed on 2026-12-16, before any of their data exists)

The EUR/CHF surprise result (Stage 4) and the hourly crypto lean (Stage 5) were found by looking at 2020 to 2026.
Testing them again on the same decisions would prove nothing, so each gets exactly one test on **new decisions
only**. Everything below is fixed now; no window, measure, instrument or threshold will be changed later, and the
results will be reported whatever they are.

**P1. EUR/CHF and the size of the surprise.** Decisions after 2025-10-30 (the last one in the EA-MPD version used
above), with the surprise from a later EA-MPD release. Measure, window and test exactly as in Stage 4: Spearman ρ
between |change of `OIS_3M`| in the monetary event window and the EUR/CHF 2-day move (0, +1); one-sided permutation
test, 10,000 draws, seed 20261215.

**P2. Crypto range in the announcement hours.** Decisions after 2026-11-30 (the last hourly data used above). One
pooled measure instead of 10 separate tests, because the five coins move together: for each Thursday, the median
over the five coins of the abnormal range of Stage 5 (13:00 to 16:00 Frankfurt time, scaled by the 8 previous
non-decision Thursdays). Decision Thursdays against the other Thursdays of the same period, Monte Carlo reference
test of the main analysis, one-sided, 10,000 draws, seed 20261215. Turnover is not tested.

**When.** Each test runs once, the first time at least 16 new decisions are available for it (with about 8 decisions
a year, around 2027/2028), so the moment of testing cannot be chosen by peeking at results. The 2 tests form one
family; Holm decides at 5%. New decision dates come from the ECB's official calendar with their press release links,
as in `analysis/ecb_decision_days.csv`.

**What it can show.** With 16 decisions, a one-sided test needs ρ of about 0.43 at 5%, and about 0.51 at the 2.5%
of Holm's first step. So P1 has less than an even chance of passing even if the relation seen so far (ρ +0.42) is
real. A failure would weaken the lead, not
disprove it; a pass would be the first confirmed finding of this study.

## Results

Generated by `python -m analysis.ecb_study` from the data of 2020-01-02 to 2026-12-14. Volume is the log of the ratio to the 30-day median: +0.69 means double, 0 means usual. Effect for moves: median on decision days divided by median on ordinary days. **Bold**: below 5% after the Holm correction. BH: Benjamini-Hochberg, reported, not used to decide. Monte Carlo draws per test: 10,000.

### All ordinary days

| Instrument | Measure | Decision days | Ordinary days | Median on decision days | Median on ordinary days | Effect | 95% interval of effect | p | p after Holm | p after BH |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BNBUSDT | daily move | 55 | 2264 | 1.55% | 1.57% | 0.99× | 0.76× to 1.56× | 0.5165 | 1.0000 | 0.8359 |
| BTCUSDT | daily move | 55 | 2264 | 1.26% | 1.37% | 0.92× | 0.75× to 1.33× | 0.6556 | 1.0000 | 0.8359 |
| ETHUSDT | daily move | 55 | 2264 | 1.72% | 1.96% | 0.88× | 0.67× to 1.31× | 0.7168 | 1.0000 | 0.8359 |
| EURCHF | 2-day move | 55 | 1565 | 0.27% | 0.24% | 1.10× | 0.79× to 1.37× | 0.2366 | 1.0000 | 0.8359 |
| EURCNY | 2-day move | 55 | 1565 | 0.31% | 0.33% | 0.92× | 0.76× to 1.40× | 0.6856 | 1.0000 | 0.8359 |
| EURGBP | 2-day move | 55 | 1565 | 0.39% | 0.27% | 1.45× | 0.98× to 1.92× | 0.0070 | 0.1190 | 0.1190 |
| EURJPY | 2-day move | 55 | 1565 | 0.47% | 0.43% | 1.09× | 0.69× to 1.61× | 0.3219 | 1.0000 | 0.8359 |
| EURPLN | 2-day move | 55 | 1565 | 0.20% | 0.26% | 0.76× | 0.52× to 1.02× | 0.9328 | 1.0000 | 0.9328 |
| EURSEK | 2-day move | 55 | 1565 | 0.28% | 0.32% | 0.86× | 0.54× to 1.12× | 0.7867 | 1.0000 | 0.8359 |
| EURUSD (main) | 2-day move | 55 | 1565 | 0.39% | 0.37% | 1.06× | 0.72× to 1.34× | 0.3604 | 1.0000 | 0.8359 |
| SOLUSDT | daily move | 50 | 2066 | 2.71% | 2.93% | 0.93× | 0.78× to 1.18× | 0.6596 | 1.0000 | 0.8359 |
| XRPUSDT | daily move | 55 | 2264 | 1.73% | 1.97% | 0.88× | 0.63× to 1.34× | 0.7723 | 1.0000 | 0.8359 |
| BNBUSDT | volume | 54 | 2240 | -0.03 | -0.04 | +0.01 | -0.09 to +0.17 | 0.4297 | 1.0000 | 0.8359 |
| BTCUSDT | volume | 54 | 2240 | +0.04 | -0.02 | +0.06 | -0.03 to +0.22 | 0.1680 | 1.0000 | 0.8359 |
| ETHUSDT | volume | 54 | 2240 | +0.01 | -0.02 | +0.03 | -0.07 to +0.14 | 0.3663 | 1.0000 | 0.8359 |
| SOLUSDT | volume | 50 | 2039 | -0.03 | -0.04 | +0.00 | -0.08 to +0.16 | 0.4759 | 1.0000 | 0.8359 |
| XRPUSDT | volume | 54 | 2240 | -0.03 | -0.03 | -0.00 | -0.10 to +0.12 | 0.4855 | 1.0000 | 0.8359 |

### Check: Thursdays only

| Instrument | Measure | Decision days | Ordinary days | Median on decision days | Median on ordinary days | Effect | 95% interval of effect | p | p after Holm | p after BH |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BNBUSDT | daily move | 55 | 308 | 1.55% | 1.86% | 0.84× | 0.61× to 1.33× | 0.8538 | 1.0000 | 0.9866 |
| BTCUSDT | daily move | 55 | 308 | 1.26% | 1.78% | 0.71× | 0.56× to 1.04× | 0.9528 | 1.0000 | 0.9866 |
| ETHUSDT | daily move | 55 | 308 | 1.72% | 2.30% | 0.75× | 0.56× to 1.18× | 0.9527 | 1.0000 | 0.9866 |
| EURCHF | 2-day move | 55 | 303 | 0.27% | 0.25% | 1.09× | 0.75× to 1.49× | 0.2929 | 1.0000 | 0.9866 |
| EURCNY | 2-day move | 55 | 303 | 0.31% | 0.34% | 0.91× | 0.73× to 1.41× | 0.6702 | 1.0000 | 0.9866 |
| EURGBP | 2-day move | 55 | 303 | 0.39% | 0.27% | 1.44× | 0.89× to 1.89× | 0.0091 | 0.1547 | 0.1547 |
| EURJPY | 2-day move | 55 | 303 | 0.47% | 0.41% | 1.14× | 0.71× to 1.77× | 0.2443 | 1.0000 | 0.9866 |
| EURPLN | 2-day move | 55 | 303 | 0.20% | 0.27% | 0.72× | 0.47× to 1.01× | 0.9792 | 1.0000 | 0.9866 |
| EURSEK | 2-day move | 55 | 303 | 0.28% | 0.37% | 0.75× | 0.48× to 1.09× | 0.9136 | 1.0000 | 0.9866 |
| EURUSD (main) | 2-day move | 55 | 303 | 0.39% | 0.38% | 1.03× | 0.69× to 1.33× | 0.4167 | 1.0000 | 0.9866 |
| SOLUSDT | daily move | 50 | 281 | 2.71% | 3.19% | 0.85× | 0.69× to 1.11× | 0.8405 | 1.0000 | 0.9866 |
| XRPUSDT | daily move | 55 | 308 | 1.73% | 2.39% | 0.72× | 0.53× to 1.17× | 0.9866 | 1.0000 | 0.9866 |
| BNBUSDT | volume | 54 | 304 | -0.03 | +0.06 | -0.09 | -0.22 to +0.09 | 0.8426 | 1.0000 | 0.9866 |
| BTCUSDT | volume | 54 | 304 | +0.04 | +0.07 | -0.03 | -0.14 to +0.15 | 0.6544 | 1.0000 | 0.9866 |
| ETHUSDT | volume | 54 | 304 | +0.01 | +0.08 | -0.07 | -0.17 to +0.08 | 0.8284 | 1.0000 | 0.9866 |
| SOLUSDT | volume | 50 | 277 | -0.03 | +0.05 | -0.08 | -0.20 to +0.08 | 0.8679 | 1.0000 | 0.9866 |
| XRPUSDT | volume | 54 | 304 | -0.03 | +0.05 | -0.08 | -0.19 to +0.05 | 0.8709 | 1.0000 | 0.9866 |

### Summary

0 of 17 comparisons are below 5% after the Holm correction.

### Exploratory: other event windows

Added after the first results (see the additions to the method). Moves only. A window (-a, +b) runs from the price at day -a-1 to the price at day +b; FX steps are TARGET days, crypto steps calendar days.

| Instrument | Window | Decision days | Ordinary days | Median on decision days | Median on ordinary days | Effect | 95% interval of effect | p | p after Holm (60 tests) | p after BH |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| BNBUSDT | (-1, +1) | 55 | 2262 | 2.94% | 2.90% | 1.02× | 0.75× to 1.64× | 0.4798 | 1.0000 | 0.7308 |
| BNBUSDT | (-1, +2) | 55 | 2151 | 3.56% | 3.39% | 1.05× | 0.69× to 1.71× | 0.3932 | 1.0000 | 0.7155 |
| BNBUSDT | (-2, +2) | 55 | 2040 | 4.21% | 3.77% | 1.12× | 0.75× to 1.78× | 0.2700 | 1.0000 | 0.7155 |
| BNBUSDT | (-3, +3) | 55 | 1818 | 5.01% | 4.52% | 1.11× | 0.82× to 1.64× | 0.3146 | 1.0000 | 0.7155 |
| BNBUSDT | (-5, +5) | 55 | 1374 | 5.56% | 5.89% | 0.94× | 0.63× to 1.26× | 0.6089 | 1.0000 | 0.7799 |
| BTCUSDT | (-1, +1) | 55 | 2262 | 2.96% | 2.61% | 1.13× | 0.89× to 1.62× | 0.2517 | 1.0000 | 0.7155 |
| BTCUSDT | (-1, +2) | 55 | 2151 | 3.17% | 2.98% | 1.07× | 0.81× to 1.44× | 0.3937 | 1.0000 | 0.7155 |
| BTCUSDT | (-2, +2) | 55 | 2040 | 3.26% | 3.47% | 0.94× | 0.63× to 1.49× | 0.6378 | 1.0000 | 0.7941 |
| BTCUSDT | (-3, +3) | 55 | 1818 | 4.91% | 4.06% | 1.21× | 0.75× to 1.77× | 0.1302 | 1.0000 | 0.7155 |
| BTCUSDT | (-5, +5) | 55 | 1374 | 5.87% | 5.40% | 1.09× | 0.78× to 1.31× | 0.3501 | 1.0000 | 0.7155 |
| ETHUSDT | (-1, +1) | 55 | 2262 | 4.19% | 3.63% | 1.15× | 0.53× to 1.72× | 0.2225 | 1.0000 | 0.7155 |
| ETHUSDT | (-1, +2) | 55 | 2151 | 2.73% | 4.22% | 0.65× | 0.49× to 1.18× | 0.9845 | 1.0000 | 0.9918 |
| ETHUSDT | (-2, +2) | 55 | 2040 | 3.07% | 4.85% | 0.63× | 0.48× to 0.99× | 0.9796 | 1.0000 | 0.9918 |
| ETHUSDT | (-3, +3) | 55 | 1818 | 5.88% | 5.91% | 0.99× | 0.51× to 1.23× | 0.5127 | 1.0000 | 0.7308 |
| ETHUSDT | (-5, +5) | 55 | 1374 | 7.25% | 7.85% | 0.92× | 0.61× to 1.35× | 0.6647 | 1.0000 | 0.7977 |
| EURCHF | (-1, +1) | 55 | 1505 | 0.31% | 0.30% | 1.04× | 0.69× to 1.48× | 0.4158 | 1.0000 | 0.7155 |
| EURCHF | (-1, +2) | 55 | 1394 | 0.42% | 0.33% | 1.27× | 0.85× to 1.57× | 0.0838 | 1.0000 | 0.7155 |
| EURCHF | (-2, +2) | 55 | 1283 | 0.45% | 0.37% | 1.21× | 0.84× to 1.51× | 0.1353 | 1.0000 | 0.7155 |
| EURCHF | (-3, +3) | 55 | 1061 | 0.51% | 0.46% | 1.12× | 0.88× to 1.65× | 0.2569 | 1.0000 | 0.7155 |
| EURCHF | (-5, +5) | 55 | 618 | 0.68% | 0.63% | 1.07× | 0.78× to 1.30× | 0.3144 | 1.0000 | 0.7155 |
| EURCNY | (-1, +1) | 55 | 1505 | 0.39% | 0.39% | 0.99× | 0.69× to 1.30× | 0.5359 | 1.0000 | 0.7308 |
| EURCNY | (-1, +2) | 55 | 1394 | 0.41% | 0.47% | 0.87× | 0.67× to 1.14× | 0.7948 | 1.0000 | 0.8927 |
| EURCNY | (-2, +2) | 55 | 1283 | 0.46% | 0.52% | 0.88× | 0.66× to 1.34× | 0.8034 | 1.0000 | 0.8927 |
| EURCNY | (-3, +3) | 55 | 1061 | 0.66% | 0.62% | 1.06× | 0.85× to 1.28× | 0.3907 | 1.0000 | 0.7155 |
| EURCNY | (-5, +5) | 55 | 618 | 0.89% | 0.74% | 1.20× | 0.83× to 1.42× | 0.1020 | 1.0000 | 0.7155 |
| EURGBP | (-1, +1) | 55 | 1505 | 0.41% | 0.33% | 1.24× | 0.93× to 1.79× | 0.0920 | 1.0000 | 0.7155 |
| EURGBP | (-1, +2) | 55 | 1394 | 0.43% | 0.37% | 1.16× | 0.76× to 1.57× | 0.1665 | 1.0000 | 0.7155 |
| EURGBP | (-2, +2) | 55 | 1283 | 0.50% | 0.41% | 1.21× | 0.97× to 1.67× | 0.1548 | 1.0000 | 0.7155 |
| EURGBP | (-3, +3) | 55 | 1061 | 0.50% | 0.51% | 0.98× | 0.75× to 1.21× | 0.5214 | 1.0000 | 0.7308 |
| EURGBP | (-5, +5) | 55 | 618 | 0.62% | 0.63% | 0.98× | 0.71× to 1.49× | 0.5562 | 1.0000 | 0.7417 |
| EURJPY | (-1, +1) | 55 | 1505 | 0.58% | 0.52% | 1.11× | 0.92× to 1.91× | 0.2722 | 1.0000 | 0.7155 |
| EURJPY | (-1, +2) | 55 | 1394 | 0.59% | 0.62% | 0.96× | 0.60× to 1.38× | 0.6485 | 1.0000 | 0.7941 |
| EURJPY | (-2, +2) | 55 | 1283 | 0.67% | 0.69% | 0.97× | 0.64× to 1.26× | 0.6109 | 1.0000 | 0.7799 |
| EURJPY | (-3, +3) | 55 | 1061 | 0.82% | 0.83% | 0.99× | 0.61× to 1.64× | 0.5297 | 1.0000 | 0.7308 |
| EURJPY | (-5, +5) | 55 | 618 | 1.06% | 1.00% | 1.06× | 0.72× to 1.37× | 0.3909 | 1.0000 | 0.7155 |
| EURPLN | (-1, +1) | 55 | 1505 | 0.25% | 0.33% | 0.76× | 0.49× to 1.09× | 0.9239 | 1.0000 | 0.9725 |
| EURPLN | (-1, +2) | 55 | 1394 | 0.37% | 0.37% | 1.02× | 0.59× to 1.22× | 0.4174 | 1.0000 | 0.7155 |
| EURPLN | (-2, +2) | 55 | 1283 | 0.27% | 0.40% | 0.67× | 0.52× to 1.04× | 0.9918 | 1.0000 | 0.9918 |
| EURPLN | (-3, +3) | 55 | 1061 | 0.40% | 0.47% | 0.86× | 0.61× to 1.27× | 0.8285 | 1.0000 | 0.9038 |
| EURPLN | (-5, +5) | 55 | 618 | 0.67% | 0.63% | 1.06× | 0.74× to 1.44× | 0.4056 | 1.0000 | 0.7155 |
| EURSEK | (-1, +1) | 55 | 1505 | 0.40% | 0.39% | 1.04× | 0.66× to 1.33× | 0.4008 | 1.0000 | 0.7155 |
| EURSEK | (-1, +2) | 55 | 1394 | 0.65% | 0.45% | 1.44× | 1.01× to 1.85× | 0.0057 | 0.3420 | 0.3420 |
| EURSEK | (-2, +2) | 55 | 1283 | 0.68% | 0.50% | 1.37× | 1.05× to 1.71× | 0.0135 | 0.7964 | 0.4050 |
| EURSEK | (-3, +3) | 55 | 1061 | 0.75% | 0.60% | 1.26× | 1.03× to 1.60× | 0.0439 | 1.0000 | 0.7155 |
| EURSEK | (-5, +5) | 55 | 618 | 0.75% | 0.73% | 1.03× | 0.78× to 1.36× | 0.4003 | 1.0000 | 0.7155 |
| EURUSD | (-1, +1) | 55 | 1505 | 0.47% | 0.44% | 1.06× | 0.67× to 1.39× | 0.3957 | 1.0000 | 0.7155 |
| EURUSD | (-1, +2) | 55 | 1394 | 0.54% | 0.53% | 1.01× | 0.70× to 1.25× | 0.4958 | 1.0000 | 0.7308 |
| EURUSD | (-2, +2) | 55 | 1283 | 0.59% | 0.59% | 1.01× | 0.76× to 1.20× | 0.4857 | 1.0000 | 0.7308 |
| EURUSD | (-3, +3) | 55 | 1061 | 0.75% | 0.71% | 1.06× | 0.60× to 1.36× | 0.3708 | 1.0000 | 0.7155 |
| EURUSD | (-5, +5) | 55 | 618 | 0.97% | 0.93% | 1.04× | 0.84× to 1.30× | 0.3705 | 1.0000 | 0.7155 |
| SOLUSDT | (-1, +1) | 50 | 2064 | 5.17% | 5.04% | 1.03× | 0.73× to 1.28× | 0.4580 | 1.0000 | 0.7308 |
| SOLUSDT | (-1, +2) | 50 | 1963 | 6.34% | 6.05% | 1.05× | 0.67× to 1.48× | 0.3967 | 1.0000 | 0.7155 |
| SOLUSDT | (-2, +2) | 50 | 1862 | 7.16% | 6.98% | 1.03× | 0.66× to 1.22× | 0.4499 | 1.0000 | 0.7308 |
| SOLUSDT | (-3, +3) | 50 | 1660 | 7.03% | 8.11% | 0.87× | 0.68× to 1.16× | 0.7646 | 1.0000 | 0.8823 |
| SOLUSDT | (-5, +5) | 50 | 1256 | 9.33% | 10.55% | 0.88× | 0.58× to 1.35× | 0.7481 | 1.0000 | 0.8801 |
| XRPUSDT | (-1, +1) | 55 | 2262 | 4.10% | 3.48% | 1.18× | 0.76× to 1.49× | 0.1861 | 1.0000 | 0.7155 |
| XRPUSDT | (-1, +2) | 55 | 2151 | 4.58% | 3.99% | 1.15× | 0.90× to 1.49× | 0.2325 | 1.0000 | 0.7155 |
| XRPUSDT | (-2, +2) | 55 | 2040 | 4.89% | 4.59% | 1.07× | 0.74× to 1.35× | 0.3314 | 1.0000 | 0.7155 |
| XRPUSDT | (-3, +3) | 55 | 1818 | 4.68% | 5.73% | 0.82× | 0.63× to 1.08× | 0.8866 | 1.0000 | 0.9499 |
| XRPUSDT | (-5, +5) | 55 | 1374 | 8.60% | 7.59% | 1.13× | 0.79× to 1.37× | 0.2107 | 1.0000 | 0.7155 |

0 of 60 exploratory comparisons are below 5% after the Holm correction within this family. Exploratory: a lead for new data, not a finding.

### Exploratory: each decision against its own recent days

Abnormal value: for moves the event move relative to the median of its own reference days d-35 to d-6 (1.00× = as usual); for volume the difference in log volume (0 = as usual). The interval resamples whole decisions. One family of 17 tests.

| Instrument | Measure | Decisions used | Left out | Reference days per decision (median) | Median abnormal value | 95% interval | p | p after Holm | p after BH |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|
| BNBUSDT | daily move | 55 | 0 | 22 | 0.77× | 0.64× to 1.18× | 0.9638 | 1.0000 | 0.9903 |
| BTCUSDT | daily move | 55 | 0 | 22 | 0.81× | 0.63× to 1.05× | 0.9397 | 1.0000 | 0.9903 |
| ETHUSDT | daily move | 55 | 0 | 22 | 0.81× | 0.68× to 1.08× | 0.9214 | 1.0000 | 0.9903 |
| EURCHF | 2-day move | 53 | 2 | 13 | 1.18× | 0.71× to 1.82× | 0.0580 | 0.9279 | 0.4930 |
| EURCNY | 2-day move | 53 | 2 | 13 | 1.11× | 0.82× to 1.40× | 0.1032 | 1.0000 | 0.5847 |
| EURGBP | 2-day move | 53 | 2 | 13 | 1.05× | 0.92× to 1.86× | 0.2222 | 1.0000 | 0.7554 |
| EURJPY | 2-day move | 53 | 2 | 13 | 1.08× | 0.75× to 1.56× | 0.1431 | 1.0000 | 0.6081 |
| EURPLN | 2-day move | 53 | 2 | 13 | 0.73× | 0.48× to 1.14× | 0.9903 | 1.0000 | 0.9903 |
| EURSEK | 2-day move | 53 | 2 | 13 | 0.90× | 0.45× to 1.19× | 0.8637 | 1.0000 | 0.9903 |
| EURUSD (main) | 2-day move | 53 | 2 | 13 | 1.24× | 0.81× to 1.45× | 0.0134 | 0.2278 | 0.2278 |
| SOLUSDT | daily move | 50 | 5 | 22 | 0.85× | 0.64× to 1.06× | 0.8975 | 1.0000 | 0.9903 |
| XRPUSDT | daily move | 55 | 0 | 22 | 0.83× | 0.60× to 1.14× | 0.9384 | 1.0000 | 0.9903 |
| BNBUSDT | volume | 54 | 1 | 22 | -0.02 | -0.20 to +0.05 | 0.6722 | 1.0000 | 0.9903 |
| BTCUSDT | volume | 54 | 1 | 22 | -0.01 | -0.16 to +0.08 | 0.5824 | 1.0000 | 0.9903 |
| ETHUSDT | volume | 54 | 1 | 22 | -0.10 | -0.14 to +0.05 | 0.9837 | 1.0000 | 0.9903 |
| SOLUSDT | volume | 49 | 6 | 22 | -0.06 | -0.24 to +0.13 | 0.8518 | 1.0000 | 0.9903 |
| XRPUSDT | volume | 54 | 1 | 22 | -0.07 | -0.25 to +0.08 | 0.9489 | 1.0000 | 0.9903 |

0 of 17 matched comparisons are below 5% after the Holm correction.

### Side check: block bootstrap for the ordinary-day median

Interval of the median on ordinary days (all ordinary days, main analysis). Blocks of consecutive ordinary days keep short-range dependence; a width ratio above 1 means the independent-days interval was too narrow.

| Instrument | Measure | Block length | Interval, independent days | Interval, blocks | Width, blocks / independent |
|---|---|--:|--:|--:|--:|
| BNBUSDT | move | 13 | 1.497% to 1.662% | 1.453% to 1.735% | 1.72 |
| BTCUSDT | move | 13 | 1.294% to 1.457% | 1.268% to 1.486% | 1.34 |
| ETHUSDT | move | 13 | 1.813% to 2.055% | 1.769% to 2.084% | 1.30 |
| EURCHF | move | 12 | 0.226% to 0.258% | 0.223% to 0.264% | 1.28 |
| EURCNY | move | 12 | 0.314% to 0.351% | 0.306% to 0.357% | 1.36 |
| EURGBP | move | 12 | 0.250% to 0.283% | 0.244% to 0.291% | 1.41 |
| EURJPY | move | 12 | 0.405% to 0.457% | 0.395% to 0.475% | 1.53 |
| EURPLN | move | 12 | 0.242% to 0.275% | 0.236% to 0.283% | 1.46 |
| EURSEK | move | 12 | 0.301% to 0.344% | 0.295% to 0.355% | 1.39 |
| EURUSD | move | 12 | 0.356% to 0.395% | 0.349% to 0.405% | 1.41 |
| SOLUSDT | move | 13 | 2.768% to 3.056% | 2.701% to 3.108% | 1.42 |
| XRPUSDT | move | 13 | 1.883% to 2.083% | 1.849% to 2.124% | 1.37 |
| BNBUSDT | volume | 13 | -0.061 to -0.018 | -0.080 to +0.006 | 2.00 |
| BTCUSDT | volume | 13 | -0.046 to -0.006 | -0.056 to +0.008 | 1.61 |
| ETHUSDT | volume | 13 | -0.042 to +0.004 | -0.059 to +0.024 | 1.81 |
| SOLUSDT | volume | 13 | -0.060 to -0.014 | -0.080 to +0.009 | 1.93 |
| XRPUSDT | volume | 13 | -0.064 to -0.005 | -0.083 to +0.016 | 1.66 |

### Exploratory: surprise size and move size (EA-MPD)

Surprise: change of the 3-month OIS rate in the ECB's monetary event window (EA-MPD, source: ECB; we use its absolute value and ranks). Spearman ρ between |surprise| and the decision-day value; one-sided permutation p; interval resamples whole decisions. Decisions without EA-MPD data are left out.

| Instrument | Class | Measure | Decisions | Spearman ρ | 95% interval | p | Holm | BH |
|---|---|---|---|---|---|---|---|---|
| BNBUSDT | crypto | move | 47 | -0.18 | -0.49 to +0.16 | 0.8879 | 1.0000 | 0.9893 |
| BTCUSDT | crypto | move | 47 | -0.22 | -0.52 to +0.10 | 0.9345 | 1.0000 | 0.9893 |
| ETHUSDT | crypto | move | 47 | -0.13 | -0.44 to +0.20 | 0.8058 | 1.0000 | 0.9893 |
| EURCHF | fx | move | 47 | +0.42 | +0.12 to +0.67 | 0.0026 | **0.0442** | 0.0442 |
| EURCNY | fx | move | 47 | +0.04 | -0.27 to +0.33 | 0.3895 | 1.0000 | 0.8546 |
| EURGBP | fx | move | 47 | +0.02 | -0.27 to +0.31 | 0.4525 | 1.0000 | 0.8546 |
| EURJPY | fx | move | 47 | +0.29 | -0.00 to +0.54 | 0.0243 | 0.3888 | 0.2065 |
| EURPLN | fx | move | 47 | +0.07 | -0.24 to +0.36 | 0.3283 | 1.0000 | 0.8546 |
| EURSEK | fx | move | 47 | +0.14 | -0.18 to +0.44 | 0.1671 | 1.0000 | 0.7101 |
| EURUSD | fx | move | 47 | +0.19 | -0.12 to +0.45 | 0.1076 | 1.0000 | 0.6097 |
| SOLUSDT | crypto | move | 42 | -0.18 | -0.45 to +0.12 | 0.8781 | 1.0000 | 0.9893 |
| XRPUSDT | crypto | move | 47 | -0.34 | -0.59 to -0.05 | 0.9893 | 1.0000 | 0.9893 |
| BNBUSDT | crypto | volume | 46 | +0.04 | -0.28 to +0.34 | 0.4051 | 1.0000 | 0.8546 |
| BTCUSDT | crypto | volume | 46 | +0.02 | -0.29 to +0.33 | 0.4281 | 1.0000 | 0.8546 |
| ETHUSDT | crypto | volume | 46 | -0.12 | -0.41 to +0.18 | 0.7765 | 1.0000 | 0.9893 |
| SOLUSDT | crypto | volume | 42 | -0.02 | -0.32 to +0.26 | 0.5521 | 1.0000 | 0.9094 |
| XRPUSDT | crypto | volume | 46 | -0.03 | -0.34 to +0.27 | 0.5884 | 1.0000 | 0.9094 |

1 of 17 are below 5% after the Holm correction: EURCHF move.

**Check: 1-month OIS instead of 3-month** — 0 of 17 below 5% after Holm.

| Instrument | Class | Measure | Decisions | Spearman ρ | 95% interval | p | Holm | BH |
|---|---|---|---|---|---|---|---|---|
| BNBUSDT | crypto | move | 47 | +0.03 | -0.29 to +0.34 | 0.4274 | 1.0000 | 0.5189 |
| BTCUSDT | crypto | move | 47 | +0.03 | -0.26 to +0.33 | 0.4067 | 1.0000 | 0.5189 |
| ETHUSDT | crypto | move | 47 | +0.08 | -0.25 to +0.39 | 0.3079 | 1.0000 | 0.5189 |
| EURCHF | fx | move | 47 | +0.08 | -0.22 to +0.35 | 0.3052 | 1.0000 | 0.5189 |
| EURCNY | fx | move | 47 | +0.13 | -0.17 to +0.41 | 0.1854 | 1.0000 | 0.4502 |
| EURGBP | fx | move | 47 | +0.25 | -0.05 to +0.51 | 0.0482 | 0.8193 | 0.3183 |
| EURJPY | fx | move | 47 | +0.15 | -0.14 to +0.41 | 0.1624 | 1.0000 | 0.4502 |
| EURPLN | fx | move | 47 | +0.03 | -0.30 to +0.34 | 0.4236 | 1.0000 | 0.5189 |
| EURSEK | fx | move | 47 | +0.06 | -0.23 to +0.35 | 0.3413 | 1.0000 | 0.5189 |
| EURUSD | fx | move | 47 | +0.19 | -0.10 to +0.46 | 0.1056 | 1.0000 | 0.3590 |
| SOLUSDT | crypto | move | 42 | -0.09 | -0.37 to +0.22 | 0.7095 | 1.0000 | 0.7539 |
| XRPUSDT | crypto | move | 47 | -0.11 | -0.40 to +0.18 | 0.7703 | 1.0000 | 0.7703 |
| BNBUSDT | crypto | volume | 46 | +0.22 | -0.08 to +0.48 | 0.0749 | 1.0000 | 0.3183 |
| BTCUSDT | crypto | volume | 46 | +0.24 | -0.07 to +0.50 | 0.0597 | 0.8954 | 0.3183 |
| ETHUSDT | crypto | volume | 46 | +0.25 | -0.04 to +0.50 | 0.0487 | 0.8193 | 0.3183 |
| SOLUSDT | crypto | volume | 42 | +0.11 | -0.20 to +0.38 | 0.2430 | 1.0000 | 0.5163 |
| XRPUSDT | crypto | volume | 46 | -0.08 | -0.37 to +0.22 | 0.7021 | 1.0000 | 0.7539 |

**Control: without the 10 decisions with a Fed announcement on their day or the day before** — 0 of 17 below 5% after Holm.

| Instrument | Class | Measure | Decisions | Spearman ρ | 95% interval | p | Holm | BH |
|---|---|---|---|---|---|---|---|---|
| BNBUSDT | crypto | move | 37 | -0.16 | -0.52 to +0.21 | 0.8301 | 1.0000 | 0.9800 |
| BTCUSDT | crypto | move | 37 | -0.24 | -0.58 to +0.15 | 0.9223 | 1.0000 | 0.9800 |
| ETHUSDT | crypto | move | 37 | -0.21 | -0.57 to +0.17 | 0.8924 | 1.0000 | 0.9800 |
| EURCHF | fx | move | 37 | +0.45 | +0.12 to +0.72 | 0.0034 | 0.0578 | 0.0578 |
| EURCNY | fx | move | 37 | +0.10 | -0.26 to +0.42 | 0.2887 | 1.0000 | 0.8190 |
| EURGBP | fx | move | 37 | -0.11 | -0.42 to +0.23 | 0.7384 | 1.0000 | 0.9800 |
| EURJPY | fx | move | 37 | +0.20 | -0.14 to +0.49 | 0.1175 | 1.0000 | 0.6658 |
| EURPLN | fx | move | 37 | +0.10 | -0.26 to +0.43 | 0.2891 | 1.0000 | 0.8190 |
| EURSEK | fx | move | 37 | +0.01 | -0.34 to +0.36 | 0.4743 | 1.0000 | 0.8958 |
| EURUSD | fx | move | 37 | +0.23 | -0.12 to +0.54 | 0.0829 | 1.0000 | 0.6658 |
| SOLUSDT | crypto | move | 33 | -0.19 | -0.51 to +0.18 | 0.8577 | 1.0000 | 0.9800 |
| XRPUSDT | crypto | move | 37 | -0.40 | -0.67 to -0.06 | 0.9938 | 1.0000 | 0.9938 |
| BNBUSDT | crypto | volume | 36 | +0.10 | -0.26 to +0.43 | 0.2636 | 1.0000 | 0.8190 |
| BTCUSDT | crypto | volume | 36 | +0.02 | -0.37 to +0.39 | 0.4463 | 1.0000 | 0.8958 |
| ETHUSDT | crypto | volume | 36 | -0.12 | -0.46 to +0.23 | 0.7647 | 1.0000 | 0.9800 |
| SOLUSDT | crypto | volume | 33 | +0.06 | -0.28 to +0.36 | 0.3706 | 1.0000 | 0.8958 |
| XRPUSDT | crypto | volume | 36 | -0.06 | -0.40 to +0.28 | 0.6397 | 1.0000 | 0.9800 |

**Check of our measure:** Spearman ρ between EA-MPD's intraday change (event window, absolute) and our daily move of the same pair on the same decision days.

| Pair | Decisions | Spearman ρ | 95% interval |
|---|---|---|---|
| EURUSD | 47 | +0.15 | -0.16 to +0.42 |
| EURGBP | 47 | +0.43 | +0.17 to +0.64 |

### Exploratory: hourly crypto around the announcement

Binance hourly klines. Each Thursday's range (ln high/low) and turnover (USDT) in the given Frankfurt hours, relative to the median of the 8 previous non-decision Thursdays. Effect: decision-day median against the other Thursdays' median, as a ratio (1.00× = as usual). One family of 10 tests per table.

**13:00 to 16:00 Frankfurt time (announcement and press conference)**

| Instrument | Measure | Decisions | Other Thursdays | Left out | Effect | 95% interval | p | Holm | BH |
|---|---|---|---|---|---|---|---|---|---|
| BTCUSDT | range | 55 | 306 | 0 | 1.18× | 0.96× to 1.43× | 0.0154 | 0.1540 | 0.1107 |
| ETHUSDT | range | 55 | 306 | 0 | 1.12× | 0.94× to 1.42× | 0.0332 | 0.2656 | 0.1107 |
| BNBUSDT | range | 55 | 306 | 0 | 1.11× | 0.95× to 1.37× | 0.1090 | 0.4850 | 0.1557 |
| XRPUSDT | range | 55 | 306 | 0 | 1.06× | 0.87× to 1.49× | 0.2210 | 0.5144 | 0.2210 |
| SOLUSDT | range | 49 | 271 | 1 | 1.08× | 0.93× to 1.31× | 0.1715 | 0.5144 | 0.2144 |
| BTCUSDT | turnover | 55 | 306 | 0 | 1.14× | 0.98× to 1.43× | 0.0259 | 0.2331 | 0.1107 |
| ETHUSDT | turnover | 55 | 306 | 0 | 1.16× | 0.93× to 1.36× | 0.0479 | 0.3353 | 0.1197 |
| BNBUSDT | turnover | 55 | 306 | 0 | 1.18× | 0.92× to 1.59× | 0.0970 | 0.4850 | 0.1557 |
| XRPUSDT | turnover | 55 | 306 | 0 | 1.16× | 0.80× to 1.43× | 0.0753 | 0.4518 | 0.1506 |
| SOLUSDT | turnover | 49 | 271 | 1 | 1.08× | 0.85× to 1.36× | 0.2034 | 0.5144 | 0.2210 |

0 of 10 are below 5% after the Holm correction.

**Placebo: 09:00 to 12:00 Frankfurt time, same days (before any announcement)**

| Instrument | Measure | Decisions | Other Thursdays | Left out | Effect | 95% interval | p | Holm | BH |
|---|---|---|---|---|---|---|---|---|---|
| BTCUSDT | range | 55 | 306 | 0 | 0.94× | 0.83× to 1.07× | 0.8756 | 1.0000 | 0.8756 |
| ETHUSDT | range | 55 | 306 | 0 | 0.97× | 0.84× to 1.18× | 0.6483 | 1.0000 | 0.8756 |
| BNBUSDT | range | 55 | 306 | 0 | 0.94× | 0.85× to 1.28× | 0.7496 | 1.0000 | 0.8756 |
| XRPUSDT | range | 55 | 306 | 0 | 1.10× | 0.74× to 1.35× | 0.1659 | 1.0000 | 0.8756 |
| SOLUSDT | range | 49 | 271 | 1 | 1.00× | 0.89× to 1.23× | 0.4869 | 1.0000 | 0.8756 |
| BTCUSDT | turnover | 55 | 306 | 0 | 0.99× | 0.77× to 1.31× | 0.5407 | 1.0000 | 0.8756 |
| ETHUSDT | turnover | 55 | 306 | 0 | 0.93× | 0.77× to 1.21× | 0.7615 | 1.0000 | 0.8756 |
| BNBUSDT | turnover | 55 | 306 | 0 | 1.02× | 0.82× to 1.38× | 0.4257 | 1.0000 | 0.8756 |
| XRPUSDT | turnover | 55 | 306 | 0 | 0.92× | 0.70× to 1.29× | 0.7881 | 1.0000 | 0.8756 |
| SOLUSDT | turnover | 49 | 271 | 1 | 1.05× | 0.90× to 1.40× | 0.3539 | 1.0000 | 0.8756 |

0 of 10 below 5% after Holm.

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

### Stage 2: intervals and other windows (written after their results, 2026-12-16)

**The main results did not change.** Adding the intervals left all 34 rows of the two main tables identical: same
medians, same p-values. The intervals use their own random generator for that reason.

**The intervals show how little 55 days can say.** EUR/USD: 1.06×, with a 95% interval of 0.72× to 1.34×. The data
fit anything from about 30% smaller to about 30% larger moves on decision days. EUR/GBP, the closest result: 1.45×,
interval 0.98× to 1.92×. "No effect found" is therefore not "no effect": a 30% larger move is well inside the interval.

**Other windows: nothing holds up.** 0 of 60 exploratory comparisons are below 5% after the correction within their
family. EUR/USD stays between 1.01× and 1.06× in every window. The lowest p-values are for EUR/SEK: (−1, +2) 1.44×,
p 0.006 before and 0.34 after the correction, with (−2, +2) and (−3, +3) close behind. Their intervals lie entirely
above 1×, which can look like a contradiction: it is not, because the intervals are **not** corrected for the
60 tests and the p-values are. Three overlapping windows of one instrument are also not three confirmations. In the
baseline window EUR/SEK was 0.86×. A possible reason, not tested: the Riksbank (Sweden's central bank) sometimes
announces in the same week. A lead to check with new data, not a finding.

**Fewer ordinary days in wide windows.** An ordinary window may not overlap any decision window, so the ±5 window
keeps 618 ordinary FX windows instead of 1,565. Ordinary windows still overlap each other, so they are not independent;
this is the weakness of the ordinary-day interval named in the method, and the subject of stage 3.

### Stage 3: matched comparison, BH, draws and blocks (written after their results, 2026-12-16)

**The main results did not change.** All 34 rows of the two main tables are identical, intervals included; only the
BH column is new.

**Matched comparison: nothing holds up either.** 0 of 17 are below 5% after Holm. The one to look at is EUR/USD, the
comparison named in advance as the main one: against its own recent days a decision-day move is 1.24× usual
(p 0.013 before the correction, 0.23 after Holm and after BH), where the comparison with all ordinary days gave
1.06×. Its interval, 0.81× to 1.45×, still includes 1×. That the one-sided p-value is low while the interval includes
1× is no error: the test keeps each event in its own period, the interval resamples whole events, and these answer
slightly different questions. Taken together: EUR/USD leans towards larger moves on decision days once each decision
is compared with its own period, but 55 decisions are not enough to tell this apart from chance. A lead, not a
finding. All five crypto pairs move **less** on decision days than in their own recent weekdays (0.77× to 0.85×),
in line with the earlier observation; the tests only ask whether moves are larger, so this is not tested.

Left out: 23 January 2020 for FX (data start, 6 reference days), 30 January 2025 for FX (its reference days fall over
Christmas and New Year, which breaks most 2-day windows: 9 left), and SOL/USDT before its listing in August 2020.

**Holm and BH agree.** BH, the less strict correction, gives no result below 5% in any family either.

**100,000 draws instead of 10,000** (`python -m analysis.ecb_study --check-draws 100000`): the 17 main p-values moved by
at most 0.015 (BNB/USDT volume, 0.430 → 0.445); EUR/GBP stays the lowest (0.0070 → 0.0061). The method section
called 0.005 the largest Monte Carlo error; it is the standard error, and differences of up to about 3 standard
errors among 17 values are expected. No conclusion changes.

**Block bootstrap: the ordinary-day intervals were too narrow, as expected.** With blocks of 12 to 13 consecutive
days they are 1.3 to 2.0 times wider (moves 1.28 to 1.72, crypto volume 1.61 to 2.00), so calm and turbulent stretches
do matter. The effect intervals in the main tables are still dominated by the 55 decision days, and the matched
comparison avoids the issue by resampling whole decisions.

### Stage 4: surprise size and move size (written after its results, 2026-12-16)

**One exploratory result passes the correction: EUR/CHF.** On the 47 covered decisions, bigger 3-month OIS surprises
went with bigger 2-day EUR/CHF moves (Spearman ρ +0.42, interval +0.12 to +0.67, Holm 0.044). A check with 100,000
draws, added after the result, gives p 0.0018 and Holm about 0.031, so the number is not a Monte Carlo accident.

**It is fragile, and it is a lead, not a finding.** With the 1-month surprise, the pre-registered check, EUR/CHF
drops to ρ +0.08. Without the 10 decisions that had a Fed announcement nearby, ρ stays at +0.45 but Holm becomes
0.058. One pass out of 17 tests, which then fails both checks, is what chance plus a real but small relation could
both produce. A possible reason, not tested: the Swiss franc reacts to euro rate expectations because the Swiss
National Bank watches the EUR/CHF rate closely.

**EUR/USD shows no relation** (ρ +0.19, Holm 1.00). **Crypto shows none, and leans the other way** (for example
XRP ρ −0.34); the test was one-sided, so this is not tested.

**The most useful result is the check of our measure.** For EUR/USD, the ECB's own intraday reaction in the event
window and our daily fixing-to-fixing move hardly agree (ρ +0.15, interval −0.16 to +0.42). For EUR/GBP they agree
better (ρ +0.43). So most of what our daily EUR/USD window records is not the reaction to the ECB but other news of
those two days. This is a likely reason why all daily-data comparisons above found nothing for EUR/USD, and the
clearest argument for Stage 5 (hourly data).

**Limits.** 47 decisions; 8 recent ones have no EA-MPD data yet. The Fed control is one control, applied by
leaving days out, and US CPI releases could not be included (see the method). Association, not cause: the surprise is
measured within minutes of the announcement, but our moves span two days.

### Stage 5: hourly crypto around the announcement (written after its results, 2026-12-16)

**No result passes the correction: 0 of 10.** In the hours of the announcement and press conference (13:00 to 16:00
Frankfurt time), crypto range and turnover were not significantly higher than on other Thursdays. The lowest is
BTC/USDT range, 1.18× (interval 0.96× to 1.43×, p 0.015, Holm 0.15).

**The pattern is consistent, but that is weaker evidence than it looks.** All 10 effects lie above 1 (1.06× to
1.18×), while the same days' morning hours, the placebo, lie around 1 (0.92× to 1.10×, 0 of 10, all Holm 1.00). The
five coins move together, so 10 upward effects are not 10 independent signs; they are closer to one or two. A pooled
test was not fixed in advance and is not computed here.

**Daily data may hide what the hours show.** In the daily analysis, crypto moved slightly *less* on decision days
(0.88× to 0.99×). A small rise in the announcement hours inside a quiet day would explain both, but that is an
interpretation, not a tested result. It fits Stage 4: the reaction, if any, sits in a few hours, and a full day
dilutes it.

**Limits.** Crypto only (no licensed free hourly FX data). The window also holds the 14:30 US data releases, which
fall on ordinary Thursdays too, so they raise both groups rather than biasing one. One window and one set of hours,
fixed in advance; no other hours were tried. Next test, to be fixed in advance: one pooled crypto measure (for
example the median abnormal range of the five coins) in the same window, on decisions after November 2026.
