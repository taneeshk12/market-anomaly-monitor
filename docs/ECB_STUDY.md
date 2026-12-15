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

## Results

Not computed yet.
