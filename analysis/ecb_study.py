"""ECB rate-decision study: python -m analysis.ecb_study

Computes the comparison described in docs/ECB_STUDY.md and replaces that file's results section.
The method section above it is not touched: it was fixed before the first result.
"""

from __future__ import annotations

import argparse
import csv
import logging
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from datetime import date, timedelta
from math import log
from pathlib import Path

import numpy as np
import psycopg2

from analysis import bootstrap, ea_mpd, hourly, matched, surprise
from analysis.event_windows import EXPLORATORY, ordinary_days, window_moves
from analysis.multiple_testing import benjamini_hochberg, holm
from ingestion.config import ROOT, db_params

logger = logging.getLogger("ecb_study")

DECISIONS = ROOT / "analysis" / "ecb_decision_days.csv"
REPORT = ROOT / "docs" / "ECB_STUDY.md"
RESULTS_HEADING = "## Results"
DISCUSSION_HEADING = "## Discussion"
GAP_DAYS = 2  # ordinary days must be further than this from a decision
VOLUME_HISTORY = 30
DRAWS = 10_000
SEED = 20261215
ALPHA = 0.05
MAIN = "EURUSD"
FOMC = ROOT / "analysis" / "fomc_announcement_days.csv"
SURPRISE = "OIS_3M"  # decides
SURPRISE_CHECK = "OIS_1M"  # reported


def read_decision_days(path: Path = DECISIONS) -> list[date]:
    with path.open(newline="") as fh:
        return [date.fromisoformat(row["date"]) for row in csv.DictReader(fh)]


# Measures. Each returns {day: value}; a day without enough data is simply missing.


def fx_two_day_moves(rates: list[tuple[date, float]]) -> dict[date, float]:
    """Absolute log change from the fixing before a day to the fixing after it. `rates`: TARGET days, sorted."""
    return {rates[i][0]: abs(log(rates[i + 1][1] / rates[i - 1][1])) for i in range(1, len(rates) - 1)}


def crypto_moves(closes: list[tuple[date, float]]) -> dict[date, float]:
    """Absolute log return, close to previous close. `closes`: sorted, consecutive days."""
    return {
        day: abs(log(close / prev))
        for (prev_day, prev), (day, close) in zip(closes, closes[1:], strict=False)
        if day - prev_day == timedelta(days=1)
    }


def relative_volumes(volumes: list[tuple[date, float]]) -> dict[date, float]:
    """log(volume / median of the 30 days before). Only earlier days are used."""
    out = {}
    for i in range(VOLUME_HISTORY, len(volumes)):
        median = float(np.median([v for _, v in volumes[i - VOLUME_HISTORY : i]]))
        day, volume = volumes[i]
        if volume > 0 and median > 0:
            out[day] = log(volume / median)
    return out


# Comparison


def split(
    measure: dict[date, float], decisions: list[date], thursdays_only: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Values on decision days, and on ordinary days (more than GAP_DAYS away from every decision)."""
    near = {d + timedelta(days=k) for d in decisions for k in range(-GAP_DAYS, GAP_DAYS + 1)}
    events = [v for day, v in measure.items() if day in set(decisions)]
    ordinary = [v for day, v in measure.items() if day not in near and (not thursdays_only or day.isoweekday() == 4)]
    return np.array(events), np.array(ordinary)


def reference_p(events: np.ndarray, ordinary: np.ndarray, rng: np.random.Generator, draws: int = DRAWS) -> float:
    """Monte Carlo test against a reference distribution of ordinary days (one-sided).

    Draws `draws` random sets of ordinary days, as many as there are events, without replacement, and returns the
    share whose median is at least the decision-day median. Not a permutation test: labels are never shuffled.
    """
    medians = np.array([np.median(rng.choice(ordinary, size=len(events), replace=False)) for _ in range(draws)])
    return (1 + int(np.sum(medians >= np.median(events)))) / (draws + 1)


@dataclass
class Row:
    symbol: str
    measure: str  # "move" or "volume"
    n_events: int
    n_ordinary: int
    event_median: float
    ordinary_median: float
    p: float
    p_holm: float = 1.0
    p_bh: float = 1.0
    window: str = ""  # empty for the baseline window
    effect_interval: tuple[float, float] = (float("nan"), float("nan"))

    @property
    def effect(self) -> str:
        if self.measure == "move":
            return f"{self.event_median / self.ordinary_median:.2f}×"
        return f"{self.event_median - self.ordinary_median:+.2f}"

    @property
    def interval(self) -> str:
        low, high = self.effect_interval
        return f"{low:.2f}× to {high:.2f}×" if self.measure == "move" else f"{low:+.2f} to {high:+.2f}"


def correct(rows) -> None:
    """Holm (decides) and Benjamini-Hochberg (reported) within one family of rows."""
    p_values = [r.p for r in rows]
    for row, p_holm, p_bh in zip(rows, holm(p_values), benjamini_hochberg(p_values), strict=True):
        row.p_holm, row.p_bh = p_holm, p_bh


def add_intervals(rows: list[Row], samples: list[tuple[np.ndarray, np.ndarray]]) -> None:
    """Bootstrap interval of each row's effect. Own random generator, so the p-values do not change."""
    rng = np.random.default_rng(bootstrap.SEED)
    for row, (events, ordinary) in zip(rows, samples, strict=True):
        effect = bootstrap.ratio if row.measure == "move" else bootstrap.difference
        row.effect_interval = bootstrap.effect_intervals(events, ordinary, effect, rng)["effect"]


def compare(
    measures: dict[tuple[str, str], dict[date, float]], decisions: list[date], thursdays_only: bool, draws: int = DRAWS
):
    rng = np.random.default_rng(SEED)
    rows, samples = [], []
    for (symbol, kind), measure in sorted(measures.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        events, ordinary = split(measure, decisions, thursdays_only)
        samples.append((events, ordinary))
        rows.append(
            Row(
                symbol,
                kind,
                len(events),
                len(ordinary),
                float(np.median(events)),
                float(np.median(ordinary)),
                reference_p(events, ordinary, rng, draws),
            )
        )
    correct(rows)
    add_intervals(rows, samples)
    return rows


def compare_windows(
    prices: dict[str, list[tuple[date, float]]], classes: dict[str, str], decisions: list[date], draws: int = DRAWS
) -> list[Row]:
    """Exploratory family: every window in EXPLORATORY for every instrument, Holm-corrected together."""
    rng = np.random.default_rng(SEED)
    rows, samples = [], []
    for window in EXPLORATORY:
        for symbol in sorted(prices):
            crypto = classes[symbol] == "crypto"
            series = prices[symbol]
            moves = window_moves(series, window, calendar_steps=crypto)
            ordinary_set = ordinary_days(moves, [d for d, _ in series], decisions, window, calendar_steps=crypto)
            events = np.array([moves[d] for d in decisions if d in moves])
            ordinary = np.array([moves[d] for d in ordinary_set])
            samples.append((events, ordinary))
            rows.append(
                Row(
                    symbol,
                    "move",
                    len(events),
                    len(ordinary),
                    float(np.median(events)),
                    float(np.median(ordinary)),
                    reference_p(events, ordinary, rng, draws),
                    window=window.label,
                )
            )
    correct(rows)
    add_intervals(rows, samples)
    return rows


@dataclass
class MatchedRow:
    symbol: str
    measure: str
    result: matched.MatchedResult
    p_holm: float = 1.0
    p_bh: float = 1.0

    @property
    def p(self) -> float:
        return self.result.p

    def show(self, value: float) -> str:
        return f"{np.exp(value):.2f}×" if self.measure == "move" else f"{value:+.2f}"


def compare_matched(
    measures: dict[tuple[str, str], dict[date, float]],
    prices: dict[str, list[tuple[date, float]]],
    classes: dict[str, str],
    decisions: list[date],
    draws: int = DRAWS,
) -> list[MatchedRow]:
    """Stage 3 family: every baseline measure, each decision against its own d-35..d-6 days."""
    rng = np.random.default_rng(SEED)
    rows = []
    for (symbol, kind), measure in sorted(measures.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        days = [d for d, _ in prices[symbol]]
        eligible = (
            matched.fx_two_calendar_day_windows(days) if classes[symbol] == "fx" else matched.crypto_weekdays(days)
        )
        pairs = matched.match(measure, eligible, decisions)
        c = matched.smallest_step(measure) if kind == "move" else 0.0
        result = matched.test(pairs, kind, c, rng, draws)
        if result.skipped:
            logger.info("%s %s: %d decision(s) without enough reference days", symbol, kind, result.skipped)
        rows.append(MatchedRow(symbol, kind, result))
    correct(rows)
    return rows


@dataclass(frozen=True)
class BlockCheck:
    symbol: str
    measure: str
    block: int
    independent: tuple[float, float]
    blocks: tuple[float, float]

    @property
    def widening(self) -> float:
        return (self.blocks[1] - self.blocks[0]) / (self.independent[1] - self.independent[0])


def block_check(measures: dict[tuple[str, str], dict[date, float]], decisions: list[date]) -> list[BlockCheck]:
    """Side check: interval of the ordinary-day median, independent days versus blocks of consecutive days."""
    out = []
    for (symbol, kind), measure in sorted(measures.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        _, ordinary = split(measure, decisions)  # in time order: the measures are built from sorted series
        rng = np.random.default_rng(bootstrap.SEED)
        independent = bootstrap.interval(bootstrap.medians(ordinary, rng))
        blocks = bootstrap.interval(bootstrap.block_medians(ordinary, rng))
        out.append(BlockCheck(symbol, kind, bootstrap.block_length(len(ordinary)), independent, blocks))
    return out


# Data and report


@dataclass
class SurpriseRow:
    symbol: str
    measure: str
    n: int
    rho: float
    rho_interval: tuple[float, float]
    p: float
    p_holm: float = 1.0
    p_bh: float = 1.0


def fomc_overlaps(decisions: list[date], path: Path = FOMC) -> set[date]:
    """Decisions with a Fed announcement on their day or the day before (inside the FX window (0, +1))."""
    with path.open(newline="") as f:
        fed = {date.fromisoformat(r["date"]) for r in csv.DictReader(f)}
    return {d for d in decisions if d in fed or d - timedelta(days=1) in fed}


def compare_surprise(
    measures: dict[tuple[str, str], dict[date, float]],
    decisions: list[date],
    surprises: dict[date, dict[str, float]],
    column: str,
    skip: set[date] = frozenset(),
    draws: int = DRAWS,
) -> list[SurpriseRow]:
    """Spearman rho between |surprise| and each decision-day measure; one family, one-sided."""
    rng, boot = np.random.default_rng(SEED), np.random.default_rng(bootstrap.SEED)
    rows = []
    for (symbol, kind), values in sorted(measures.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        days = [d for d in decisions if d not in skip and d in values and column in surprises.get(d, {})]
        x = np.array([abs(surprises[d][column]) for d in days])
        y = np.array([values[d] for d in days])
        rows.append(
            SurpriseRow(
                symbol,
                kind,
                len(days),
                surprise.spearman(x, y),
                surprise.interval(x, y, boot, draws),
                surprise.permutation_p(x, y, rng, draws),
            )
        )
    correct(rows)
    return rows


def measure_check(measures, decisions, surprises, draws: int = DRAWS) -> list[tuple[str, int, float, tuple]]:
    """Does our daily move follow the intraday move EA-MPD measured in the event window?"""
    boot = np.random.default_rng(bootstrap.SEED)
    result = []
    for pair in ("EURUSD", "EURGBP"):
        ours = measures.get((pair, "move"), {})
        days = [d for d in decisions if d in ours and pair in surprises.get(d, {})]
        x = np.array([abs(surprises[d][pair]) for d in days])
        y = np.array([ours[d] for d in days])
        result.append((pair, len(days), surprise.spearman(x, y), surprise.interval(x, y, boot, draws)))
    return result


def surprise_table(rows: list[SurpriseRow], classes: dict[str, str]) -> list[str]:
    lines = [
        "| Instrument | Class | Measure | Decisions | Spearman ρ | 95% interval | p | Holm | BH |",
        "|" + "---|" * 9,
    ]
    for r in rows:
        bold = "**" if r.p_holm < ALPHA else ""
        low, high = r.rho_interval
        lines.append(
            f"| {r.symbol} | {classes[r.symbol]} | {r.measure} | {r.n} | {r.rho:+.2f} | {low:+.2f} to {high:+.2f} "
            f"| {r.p:.4f} | {bold}{r.p_holm:.4f}{bold} | {r.p_bh:.4f} |"
        )
    return lines


def surprise_section(main, check, no_fed, n_fed, checks, classes) -> list[str]:
    hits = [r for r in main if r.p_holm < ALPHA]
    return [
        "### Exploratory: surprise size and move size (EA-MPD)",
        "",
        "Surprise: change of the 3-month OIS rate in the ECB's monetary event window (EA-MPD, source: ECB; we use "
        "its absolute value and ranks). Spearman ρ between |surprise| and the decision-day value; one-sided "
        "permutation p; interval resamples whole decisions. Decisions without EA-MPD data are left out.",
        "",
        *surprise_table(main, classes),
        "",
        f"{len(hits)} of {len(main)} are below {ALPHA:.0%} after the Holm correction"
        + (": " + ", ".join(f"{r.symbol} {r.measure}" for r in hits) + "." if hits else "."),
        "",
        f"**Check: 1-month OIS instead of 3-month** — {sum(r.p_holm < ALPHA for r in check)} of {len(check)} "
        "below 5% after Holm.",
        "",
        *surprise_table(check, classes),
        "",
        f"**Control: without the {n_fed} decisions with a Fed announcement on their day or the day before** — "
        f"{sum(r.p_holm < ALPHA for r in no_fed)} of {len(no_fed)} below 5% after Holm.",
        "",
        *surprise_table(no_fed, classes),
        "",
        "**Check of our measure:** Spearman ρ between EA-MPD's intraday change (event window, absolute) and our "
        "daily move of the same pair on the same decision days.",
        "",
        "| Pair | Decisions | Spearman ρ | 95% interval |",
        "|---|---|---|---|",
        *[f"| {p} | {n} | {rho:+.2f} | {lo:+.2f} to {hi:+.2f} |" for p, n, rho, (lo, hi) in checks],
        "",
    ]


@dataclass
class HourlyRow:
    symbol: str
    measure: str  # "range" or "turnover"
    n_events: int
    n_other: int
    left_out: int  # decisions without a complete window or history
    effect: float  # ratio: exp(decision median - other median) of the abnormal log values
    effect_interval: tuple[float, float]
    p: float
    p_holm: float = 1.0
    p_bh: float = 1.0


def compare_hourly(bars_by_symbol, decisions: list[date], hours: tuple[int, int], draws: int = DRAWS):
    """Decision Thursdays against other Thursdays, in the given Frankfurt hours; one family."""
    rng, boot = np.random.default_rng(SEED), np.random.default_rng(bootstrap.SEED)
    chosen = set(decisions)
    rows = []
    for index, measure in enumerate(("range", "turnover")):
        for symbol in hourly.SYMBOLS:
            bars = bars_by_symbol[symbol]
            days = hourly.thursdays(min(bars).date(), max(bars).date())
            values = {}
            for day in days:
                found = hourly.window(bars, day, hours)
                if found is not None:
                    values[day] = found[index]
            scaled = hourly.abnormal(values, chosen)
            events = np.array([scaled[d] for d in decisions if d in scaled])
            covered = [d for d in decisions if min(days) <= d <= max(days)]
            other = np.array([v for d, v in scaled.items() if d not in chosen])
            low, high = bootstrap.effect_intervals(events, other, bootstrap.difference, boot, draws)["effect"]
            rows.append(
                HourlyRow(
                    symbol,
                    measure,
                    len(events),
                    len(other),
                    len(covered) - len(events),
                    float(np.exp(np.median(events) - np.median(other))),
                    (float(np.exp(low)), float(np.exp(high))),
                    reference_p(events, other, rng, draws),
                )
            )
    correct(rows)
    return rows


def hourly_table(rows: list[HourlyRow]) -> list[str]:
    lines = [
        "| Instrument | Measure | Decisions | Other Thursdays | Left out | Effect | 95% interval | p | Holm | BH |",
        "|" + "---|" * 10,
    ]
    for r in rows:
        bold = "**" if r.p_holm < ALPHA else ""
        low, high = r.effect_interval
        lines.append(
            f"| {r.symbol} | {r.measure} | {r.n_events} | {r.n_other} | {r.left_out} | {r.effect:.2f}× "
            f"| {low:.2f}× to {high:.2f}× | {r.p:.4f} | {bold}{r.p_holm:.4f}{bold} | {r.p_bh:.4f} |"
        )
    return lines


def hourly_section(event_rows: list[HourlyRow], placebo_rows: list[HourlyRow]) -> list[str]:
    hits = [r for r in event_rows if r.p_holm < ALPHA]
    return [
        "### Exploratory: hourly crypto around the announcement",
        "",
        "Binance hourly klines. Each Thursday's range (ln high/low) and turnover (USDT) in the given Frankfurt hours, "
        f"relative to the median of the {hourly.HISTORY} previous non-decision Thursdays. Effect: decision-day median "
        "against the other Thursdays' median, as a ratio (1.00× = as usual). One family of 10 tests per table.",
        "",
        "**13:00 to 16:00 Frankfurt time (announcement and press conference)**",
        "",
        *hourly_table(event_rows),
        "",
        f"{len(hits)} of {len(event_rows)} are below {ALPHA:.0%} after the Holm correction"
        + (": " + ", ".join(f"{r.symbol} {r.measure}" for r in hits) + "." if hits else "."),
        "",
        "**Placebo: 09:00 to 12:00 Frankfurt time, same days (before any announcement)**",
        "",
        *hourly_table(placebo_rows),
        "",
        f"{sum(r.p_holm < ALPHA for r in placebo_rows)} of {len(placebo_rows)} below {ALPHA:.0%} after Holm.",
        "",
    ]


def read_measures(
    conn,
) -> tuple[dict[tuple[str, str], dict[date, float]], dict[str, str], dict[str, list[tuple[date, float]]]]:
    """Baseline measures per (symbol, measure), the asset class per symbol, and the price series per symbol."""
    series: dict[str, list] = defaultdict(list)
    classes = {}
    with conn.cursor() as cur:
        cur.execute(
            """select i.symbol, i.asset_class, d.date, f.rate, null, null
                 from fact_fx_daily f join dim_instrument i using (instrument_key) join dim_date d using (date_key)
               union all
               select i.symbol, i.asset_class, d.date, null, p.close, p.volume
                 from fact_price_daily p join dim_instrument i using (instrument_key) join dim_date d using (date_key)
               order by 1, 3"""
        )
        for symbol, asset_class, day, rate, close, volume in cur:
            classes[symbol] = asset_class
            series[symbol].append((day, float(rate if rate is not None else close), volume))
    measures, prices = {}, {}
    for symbol, rows in series.items():
        prices[symbol] = [(d, v) for d, v, _ in rows]
        values = [(d, v) for d, v, _ in rows]
        if classes[symbol] == "fx":
            measures[(symbol, "move")] = fx_two_day_moves(values)
        else:
            measures[(symbol, "move")] = crypto_moves(values)
            measures[(symbol, "volume")] = relative_volumes([(d, float(vol)) for d, _, vol in rows])
    return measures, classes, prices


def table(rows: list[Row], classes: dict[str, str]) -> list[str]:
    lines = [
        "| Instrument | Measure | Decision days | Ordinary days | Median on decision days | Median on ordinary days "
        "| Effect | 95% interval of effect | p | p after Holm | p after BH |",
        "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for r in rows:
        if r.measure == "move":
            what = "2-day move" if classes[r.symbol] == "fx" else "daily move"
            values = f"{100 * r.event_median:.2f}% | {100 * r.ordinary_median:.2f}%"
        else:
            what, values = "volume", f"{r.event_median:+.2f} | {r.ordinary_median:+.2f}"
        mark = " **" if r.p_holm < ALPHA else ""
        lines.append(
            f"| {r.symbol}{' (main)' if r.symbol == MAIN else ''} | {what} | {r.n_events} | {r.n_ordinary} | {values} "
            f"| {r.effect} | {r.interval} | {r.p:.4f} | {r.p_holm:.4f}{mark} | {r.p_bh:.4f} |"
        )
    return lines


def window_table(rows: list[Row]) -> list[str]:
    lines = [
        "| Instrument | Window | Decision days | Ordinary days | Median on decision days | Median on ordinary days "
        "| Effect | 95% interval of effect | p | p after Holm (60 tests) | p after BH |",
        "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for r in sorted(rows, key=lambda r: (r.symbol, [w.label for w in EXPLORATORY].index(r.window))):
        mark = " **" if r.p_holm < ALPHA else ""
        lines.append(
            f"| {r.symbol} | {r.window} | {r.n_events} | {r.n_ordinary} | {100 * r.event_median:.2f}% "
            f"| {100 * r.ordinary_median:.2f}% | {r.effect} | {r.interval} | {r.p:.4f} | {r.p_holm:.4f}{mark} "
            f"| {r.p_bh:.4f} |"
        )
    return lines


def matched_table(rows: list[MatchedRow], classes: dict[str, str]) -> list[str]:
    lines = [
        "| Instrument | Measure | Decisions used | Left out | Reference days per decision (median) "
        "| Median abnormal value | 95% interval | p | p after Holm | p after BH |",
        "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for r in rows:
        what = ("2-day move" if classes[r.symbol] == "fx" else "daily move") if r.measure == "move" else "volume"
        low, high = r.result.interval
        mark = " **" if r.p_holm < ALPHA else ""
        lines.append(
            f"| {r.symbol}{' (main)' if r.symbol == MAIN else ''} | {what} | {r.result.n_events} | {r.result.skipped} "
            f"| {r.result.reference_days:.0f} | {r.show(r.result.median_abnormal)} | {r.show(low)} to {r.show(high)} "
            f"| {r.p:.4f} | {r.p_holm:.4f}{mark} | {r.p_bh:.4f} |"
        )
    return lines


def block_table(rows: list[BlockCheck]) -> list[str]:
    def fmt(r: BlockCheck, iv: tuple[float, float]) -> str:
        return f"{100 * iv[0]:.3f}% to {100 * iv[1]:.3f}%" if r.measure == "move" else f"{iv[0]:+.3f} to {iv[1]:+.3f}"

    lines = [
        "| Instrument | Measure | Block length | Interval, independent days | Interval, blocks "
        "| Width, blocks / independent |",
        "|---|---|--:|--:|--:|--:|",
    ]
    for r in rows:
        lines.append(
            f"| {r.symbol} | {r.measure} | {r.block} | {fmt(r, r.independent)} | {fmt(r, r.blocks)} "
            f"| {r.widening:.2f} |"
        )
    return lines


def results_section(
    main: list[Row],
    thursdays: list[Row],
    windows: list[Row],
    matched_rows: list[MatchedRow],
    blocks: list[BlockCheck],
    classes: dict[str, str],
    first: date,
    last: date,
    draws: int = DRAWS,
    surprise_lines: list[str] | None = None,
    hourly_lines: list[str] | None = None,
) -> str:
    significant = [r for r in main if r.p_holm < ALPHA]
    leads = [r for r in windows if r.p_holm < ALPHA]
    lines = [
        RESULTS_HEADING,
        "",
        f"Generated by `python -m analysis.ecb_study` from the data of {first} to {last}. "
        f"Volume is the log of the ratio to the 30-day median: +0.69 means double, 0 means usual. "
        f"Effect for moves: median on decision days divided by median on ordinary days. "
        f"**Bold**: below {ALPHA:.0%} after the Holm correction. BH: Benjamini-Hochberg, reported, not used to decide. "
        f"Monte Carlo draws per test: {draws:,}.",
        "",
        "### All ordinary days",
        "",
        *table(main, classes),
        "",
        "### Check: Thursdays only",
        "",
        *table(thursdays, classes),
        "",
        "### Summary",
        "",
        f"{len(significant)} of {len(main)} comparisons are below {ALPHA:.0%} after the Holm correction"
        + (": " + ", ".join(f"{r.symbol} {r.measure}" for r in significant) + "." if significant else "."),
        "",
        "### Exploratory: other event windows",
        "",
        "Added after the first results (see the additions to the method). Moves only. A window (-a, +b) runs from the "
        "price at day -a-1 to the price at day +b; FX steps are TARGET days, crypto steps calendar days.",
        "",
        *window_table(windows),
        "",
        f"{len(leads)} of {len(windows)} exploratory comparisons are below {ALPHA:.0%} after the Holm correction "
        "within this family"
        + (": " + ", ".join(f"{r.symbol} {r.window}" for r in leads) + "." if leads else ".")
        + " Exploratory: a lead for new data, not a finding.",
        "",
        "### Exploratory: each decision against its own recent days",
        "",
        "Abnormal value: for moves the event move relative to the median of its own reference days d-35 to d-6 "
        "(1.00× = as usual); for volume the difference in log volume (0 = as usual). The interval resamples whole "
        "decisions. One family of 17 tests.",
        "",
        *matched_table(matched_rows, classes),
        "",
        f"{sum(r.p_holm < ALPHA for r in matched_rows)} of {len(matched_rows)} matched comparisons are below "
        f"{ALPHA:.0%} after the Holm correction.",
        "",
        "### Side check: block bootstrap for the ordinary-day median",
        "",
        "Interval of the median on ordinary days (all ordinary days, main analysis). Blocks of consecutive ordinary "
        "days keep short-range dependence; a width ratio above 1 means the independent-days interval was too narrow.",
        "",
        *block_table(blocks),
        "",
        *(
            surprise_lines
            or [
                "### Exploratory: surprise size and move size (EA-MPD)",
                "",
                "Not computed: EA-MPD file missing. Run `make surprises` first.",
                "",
            ]
        ),
        *(
            hourly_lines
            or [
                "### Exploratory: hourly crypto around the announcement",
                "",
                "Not computed: hourly files missing. Run `make hourly` first.",
                "",
            ]
        ),
    ]
    return "\n".join(lines)


def write_report(section: str, path: Path = REPORT) -> None:
    """Replace the results; keep the method before them and the hand-written discussion after them."""
    text = path.read_text()
    head = text[: text.index(RESULTS_HEADING)]
    tail = text[text.index(DISCUSSION_HEADING) :] if DISCUSSION_HEADING in text else ""
    path.write_text(head + section + ("\n" + tail if tail else ""))


def check_draws(measures, decisions, draws: int) -> None:
    """Print the main p-values with the default and with `draws` Monte Carlo draws. Writes nothing."""
    base = compare(measures, decisions, thursdays_only=False)
    more = compare(measures, decisions, thursdays_only=False, draws=draws)
    print(f"| Instrument | Measure | p, {DRAWS:,} draws | p, {draws:,} draws | difference |")
    for a, b in zip(base, more, strict=True):
        print(f"| {a.symbol} | {a.measure} | {a.p:.4f} | {b.p:.4f} | {b.p - a.p:+.4f} |")
    print(f"Largest difference: {max(abs(a.p - b.p) for a, b in zip(base, more, strict=True)):.4f}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m analysis.ecb_study", description=__doc__)
    parser.add_argument("--draws", type=int, default=DRAWS, help="Monte Carlo draws per test (default %(default)s)")
    parser.add_argument("--check-draws", type=int, metavar="N", help="only compare main p-values with N draws")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    decisions = read_decision_days()
    with closing(psycopg2.connect(**db_params())) as conn:
        measures, classes, prices = read_measures(conn)
    days = [d for m in measures.values() for d in m]
    decisions = [d for d in decisions if min(days) <= d <= max(days)]
    if args.check_draws:
        check_draws(measures, decisions, args.check_draws)
        return
    main_rows = compare(measures, decisions, thursdays_only=False, draws=args.draws)
    thursday_rows = compare(measures, decisions, thursdays_only=True, draws=args.draws)
    window_rows = compare_windows(prices, classes, decisions, args.draws)
    matched_rows = compare_matched(measures, prices, classes, decisions, args.draws)
    blocks = block_check(measures, decisions)
    surprise_lines = None
    if ea_mpd.PATH.exists():
        surprises = ea_mpd.read()
        fed = fomc_overlaps(decisions)
        surprise_lines = surprise_section(
            compare_surprise(measures, decisions, surprises, SURPRISE, draws=args.draws),
            compare_surprise(measures, decisions, surprises, SURPRISE_CHECK, draws=args.draws),
            compare_surprise(measures, decisions, surprises, SURPRISE, skip=fed, draws=args.draws),
            len([d for d in fed if SURPRISE in surprises.get(d, {})]),
            measure_check(measures, decisions, surprises, args.draws),
            classes,
        )
    else:
        logger.warning("EA-MPD file missing; surprise analysis skipped (make surprises)")
    hourly_lines = None
    if all((hourly.RAW / symbol).exists() for symbol in hourly.SYMBOLS):
        bars = {symbol: hourly.read(symbol) for symbol in hourly.SYMBOLS}
        hourly_lines = hourly_section(
            compare_hourly(bars, decisions, hourly.EVENT_HOURS, args.draws),
            compare_hourly(bars, decisions, hourly.PLACEBO_HOURS, args.draws),
        )
    else:
        logger.warning("hourly files missing; hourly analysis skipped (make hourly)")
    write_report(
        results_section(
            main_rows,
            thursday_rows,
            window_rows,
            matched_rows,
            blocks,
            classes,
            min(days),
            max(days),
            args.draws,
            surprise_lines,
            hourly_lines,
        )
    )
    print(f"{len(decisions)} decision days; wrote {REPORT.relative_to(ROOT)}")
    print("\n".join(table(main_rows, classes)))


if __name__ == "__main__":
    main()
