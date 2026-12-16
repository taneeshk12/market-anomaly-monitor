# The ECB study's methods, explained

A plain-language guide to every method in the [ECB study](ECB_REPORT.md): what problem it solves, the formula, a
small worked example, its limits, and how to describe it in one or two sentences. Numbers in examples are made up
for illustration unless they say "result"; results come from [ECB_STUDY.md](ECB_STUDY.md).

## 1. Event study: decision days against ordinary days

**Problem.** Do markets move more when the ECB announces a decision?
**Idea.** Compare a measure on the 55 decision days with the same measure on days far from any decision.
**Measure.** Absolute log move |ln(P_after / P_before)|. Logs make +10% and −10% comparable and add up over days.
Example: 1.1000 → 1.1055 gives |ln(1.005)| = 0.50%.
**Effect.** Median on decision days / median on ordinary days. Medians, because a few crisis days (March 2020) would
dominate a mean. Result: EUR/USD 1.06×.
**Limit.** Comparing days is not a cause: other news falls on decision days too.
**One sentence.** "I compared absolute moves on 55 scheduled ECB decision days with ordinary days, using medians to
stay robust to crisis outliers."

## 2. Monte Carlo reference test (p-value)

**Problem.** Is 1.06× more than chance?
**Method.** Draw 55 ordinary days at random, take their median, repeat 10,000 times. p = share of draws with a median
at least as high as the real decision-day median: (1 + count) / (10,000 + 1).
Example: 120 of 10,000 draws reach it → p ≈ 0.012.
**Why not a t-test.** Moves are skewed and heavy-tailed; this test assumes nothing about their shape.
**Fixed seed** (20261215): anyone who reruns gets the same p-values.
**Monte Carlo error** ≈ √(p(1−p)/draws): about 0.002 at p = 0.05. Checked with 100,000 draws.

## 3. Multiple testing: Holm and Benjamini–Hochberg

**Problem.** 17 tests at 5% each: by chance alone, about 1 in 20 passes.
**Holm** (decides). Sort the p-values; multiply the smallest by 17, the next by 16, and so on, keeping the sequence
non-decreasing. Controls the chance of *any* false finding (family-wise error rate).
Example: smallest p 0.007 × 17 = 0.119 → not significant (result: EUR/GBP).
**BH** (reported). p × 17 / rank: controls the expected *share* of false findings. Less strict.
**One sentence.** "I corrected for 17 tests with Holm, so a lucky single test cannot pass as a finding."

## 4. Bootstrap intervals

**Problem.** A p-value says "surprising or not"; an interval says "how big, and how sure".
**Method.** Resample the data with replacement 10,000 times, recompute the effect each time, keep the middle 95%.
Result: EUR/USD 0.72× to 1.34× — it includes 1×, so "no difference" fits the data.
**Block bootstrap** (side check). Days next to each other are similar (volatility clusters). Resampling blocks of
~13 consecutive days keeps that; the ordinary-day intervals became 1.3–2.0× wider.

## 5. Event windows

**Problem.** A reaction may start early (leaks, positioning) or last longer.
**Window (−a, +b).** From the price a+1 days before to b days after. Five windows tested: 0 of 60 pass.
**Rule.** Wider is not better: it adds noise from other news. Windows were fixed before seeing results.

## 6. Matched comparison

**Problem.** 2022 was more volatile than 2024; comparing with all ordinary days mixes periods.
**Method.** Compare each decision only with its own reference days, 35 to 6 days before it.
Abnormal value = ln(event move / median of its reference moves). 0 = usual, +0.41 = 1.5×.
**Zero moves.** Rounded prices make some moves exactly 0, and ln(0) does not exist. Adding c, the instrument's
smallest non-zero move, to both sides fixes this: ln((x + c) / (m + c)).

## 7. Surprise measure (EA-MPD)

**Problem.** An expected decision is not news. Markets react to the surprise.
**Measure.** Change in the 3-month OIS rate (the market's expected policy rate) in the minutes around the
announcement, from the ECB's own database. Example: 3.50% → 3.58% = +8 bp, hawkish.
**Test.** Spearman ρ between |surprise| and the move: the correlation of the ranks.
Example: ranks (1,2,3,4) and (1,3,2,4): ρ = 1 − 6·Σd² / (n(n²−1)) = 1 − 6·2/60 = 0.8.
Ranks ignore scale and limit outliers.
**Result.** EUR/CHF ρ +0.42 passed Holm but failed both checks fixed in advance → a lead, not a finding. Our daily
EUR/USD move and the ECB's intraday reaction barely agree (ρ +0.15): daily data misses most of the reaction.

## 8. Controls

**Problem.** A Fed announcement the evening before an ECB decision falls inside our FX window.
**Method.** Rerun without those 10 decisions. With 47 events, a regression with many controls would be unstable;
leaving days out is simple and transparent.
**Three kinds of design** (know the difference):
- *Event-study comparison:* are decision days different? Association.
- *Regression with controls:* holds other measured factors constant. Still association; unmeasured factors remain.
- *Causal design:* needs variation that is as good as random, for example the surprise measured in minutes, where
  little else happens. Our two-day windows are not tight enough for a causal claim.

## 9. Hourly data and a placebo

**Problem.** A reaction that lasts two hours is diluted in a day.
**Method.** Crypto range and turnover in 13:00–16:00 Frankfurt time, each Thursday scaled by its 8 previous
non-decision Thursdays, decision Thursdays against the others.
**Placebo.** The same test at 09:00–12:00, before the announcement. If both windows stand out, the days are unusual,
not the announcement.
**Result.** 0 of 10 pass; all 10 effects 1.06× to 1.18×, placebo about 1.0×. The five coins move together, so this
is one consistent lean, not ten pieces of evidence.

## 10. Research practice used throughout

- **Pre-registration.** Every method section was committed before its results; `git log` proves the order.
- **Reproducibility.** Fixed seeds; `make study` twice gives byte-identical results and charts.
- **Honest labels.** Confirmed (none), exploratory leads (EUR/CHF surprise, hourly crypto lean), hypotheses
  (Bank of England Thursdays for EUR/GBP; Swiss franc and euro rate expectations).
- **Power.** 55 decisions can only detect effects of about 1.5× or more; a null result here is "not found", not
  "no effect".

## Interview summary

"I built a pre-registered event study of 55 ECB rate decisions on euro FX and crypto. No effect survived correction
for multiple testing in daily data. I then added the ECB's own high-frequency surprise measure and hourly crypto
data. They showed why: daily moves barely track the intraday reaction, and the crypto lean sits in the announcement
hours, with a flat placebo. I report those as leads to test on new decisions, not as findings."
