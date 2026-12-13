# How the evaluation labels were made

These rules were written before the detector was scored against any labels.

## Events (`detection/labels/events.csv`)

- An event is a publicly reported piece of news about one of the 12 instruments, or about something that directly
  concerns it, between March 2020 and December 2026. It needs a news or official source.
- Events are chosen because they were news, not because the price moved a lot. Events that may have had little
  effect on the price are included on purpose.
- The date is the day the news became public (UTC for crypto, Frankfurt date for FX). News from a weekend is dated
  to that weekend day.
- Each event is assigned to one instrument. Once scoring has started, no event is removed or re-dated to improve a
  result. Corrections of factual errors are noted in this file.
- Left out: BTCUSDT on 2020-03-12 and EURUSD on 2022-11-11. They were used as examples while building the detector.

## Ordinary days (`detection/labels/ordinary_days.csv`)

- 10 days per instrument, drawn at random with a fixed seed from the days that have a score.
- Days close to a listed event for the same instrument are excluded (7 calendar days either side).
- They are *assumed* to be ordinary. Nobody checked the news for them, so some may be real events, and a "false
  alert" on them is not always the detector's mistake.

## Scoring rule

- A label counts as flagged if there is an alert, for price or volume, on its date or on the next day with data.
  The extra day is needed because ECB rates are set at 14:15, before much of the day's news.
- The same rule is applied to events and ordinary days.

## Who labelled

The events were drafted by an AI assistant (Claude) from web sources. The `checked` column says whether the project
owner has checked the source and date. The assistant had already seen the two largest moves of each instrument while
testing the pipeline, so the list is not fully independent of the data.

## Comparing the two detectors

Written after the baseline's results were known, but before the Mahalanobis detector was scored.

- Only the crypto labels are used. The ECB publishes no price range or volume, so the Mahalanobis detector has
  nothing to combine for FX.
- Main comparison: each detector with its own limit, fixed in advance (3.5 and 4.23, equally strict in theory).
- Second comparison: the Mahalanobis limit is moved until it flags as many crypto days as the baseline. This is
  needed because a detector can find more events simply by raising more alerts. It uses no labels.
