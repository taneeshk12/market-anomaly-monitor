"""Charts of the ECB study: python -m analysis.figures  ->  docs/images/ecb/*.png

Every chart is drawn from the same data and functions as docs/ECB_STUDY.md; nothing is simulated.
Colours: decision days blue, ordinary days orange (checked for colour blindness on a white background; orange is
pale, so lines carry direct labels and the two groups also differ in marker shape).
"""

from __future__ import annotations

from contextlib import closing
from datetime import date

import matplotlib

matplotlib.use("Agg")  # files only, no window
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import psycopg2  # noqa: E402

from analysis import bootstrap, ea_mpd, ecb_study, hourly  # noqa: E402
from analysis.event_windows import EXPLORATORY, Window, window_moves  # noqa: E402
from ingestion.config import ROOT, db_params  # noqa: E402

OUT = ROOT / "docs" / "images" / "ecb"
EVENT, ORDINARY = "#257de0", "#f47230"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
OFFSETS = range(-5, 6)

plt.rcParams.update(
    {
        "font.size": 10,
        "axes.edgecolor": "#cccccc",
        "axes.labelcolor": MUTED,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlecolor": TEXT,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "legend.frameon": False,
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "lines.linewidth": 2,
    }
)


# Calculations (tested in tests/unit/test_figures.py)


def ecdf(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sorted values and the share of values at or below each: the empirical distribution function."""
    x = np.sort(values)
    return x, np.arange(1, len(x) + 1) / len(x)


def event_time_profile(
    prices: list[tuple[date, float]], decisions: list[date], calendar_steps: bool
) -> dict[int, np.ndarray]:
    """One-step absolute moves at each step k from -5 to +5 around every decision (k = 0: the decision day)."""
    moves = window_moves(prices, Window(0, 0), calendar_steps)
    days = [d for d, _ in prices]
    index = {d: i for i, d in enumerate(days)}
    out = {}
    for k in OFFSETS:
        values = []
        for d in decisions:
            if d not in index:
                continue
            if calendar_steps:
                target = date.fromordinal(d.toordinal() + k)
            else:
                i = index[d] + k
                target = days[i] if 0 <= i < len(days) else None
            if target in moves:
                values.append(moves[target])
        out[k] = np.array(values)
    return out


# Charts


def note(fig, text: str) -> None:
    fig.text(0.0, -0.02, text, ha="left", va="top", fontsize=8, color=MUTED, wrap=True)


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, facecolor="white")
    plt.close(fig)
    print(f"wrote docs/images/ecb/{name}")


def distributions(
    measures, decisions, pairs: list[tuple[str, str, str]], name: str, title: str, unit: str, caption: str
) -> None:
    fig, axes = plt.subplots(1, len(pairs), figsize=(4.2 * len(pairs), 3.6), squeeze=False)
    for ax, (symbol, kind, label) in zip(axes[0], pairs, strict=True):
        events, ordinary = ecb_study.split(measures[(symbol, kind)], decisions)
        scale = 100 if kind == "move" else 1
        for values, colour, who in ((ordinary, ORDINARY, "ordinary days"), (events, EVENT, "decision days")):
            x, y = ecdf(values * scale)
            ax.step(x, y, where="post", color=colour, label=f"{who} (n={len(values)})")
            median = float(np.median(values * scale))
            ax.plot([median], [0.5], "o" if who.startswith("decision") else "s", color=colour, ms=6, mec="white")
        ax.axhline(0.5, color=MUTED, lw=1, ls=(0, (6, 4)))
        ax.set_title(label, loc="left")
        ax.set_xlabel(unit)
        ax.set_ylim(0, 1.01)
        if kind == "move":
            ax.set_xlim(0, float(np.quantile(ordinary * scale, 0.98)))
        ax.legend(loc="lower right", fontsize=8, bbox_to_anchor=(1.0, 0.02))
    axes[0][0].set_ylabel("share of days at or below")
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    note(
        fig,
        "Each line shows what share of days had a value at or below the x value; a line further right means larger "
        "values. Dots mark the medians (where the line crosses 0.5). " + caption,
    )
    save(fig, name)


def forest(main_rows, matched_rows, name: str) -> None:
    rows = [r for r in main_rows if r.measure == "move"]
    by_symbol = {r.symbol: r for r in matched_rows if r.measure == "move"}
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows, strict=True):
        low, high = r.effect_interval
        ax.plot([low, high], [yi + 0.15] * 2, color=EVENT, lw=2)
        ax.plot(r.event_median / r.ordinary_median, yi + 0.15, "o", color=EVENT, ms=7, mec="white")
        m = by_symbol[r.symbol]
        mlow, mhigh = np.exp(m.result.interval)
        ax.plot([mlow, mhigh], [yi - 0.15] * 2, color=ORDINARY, lw=2)
        ax.plot(np.exp(m.result.median_abnormal), yi - 0.15, "s", color=ORDINARY, ms=6, mec="white")
    ax.axvline(1, color=MUTED, lw=1.5, ls=(0, (6, 4)))
    ax.text(1.0, -0.75, " 1× = no difference", color=MUTED, fontsize=8, va="center")
    ax.set_ylim(-1.1, len(rows) - 0.5)
    ax.set_xscale("log")
    ticks = [0.5, 0.75, 1, 1.5, 2]
    ax.set_xticks(ticks, [f"{t:g}×" for t in ticks])
    ax.minorticks_off()
    ax.set_yticks(y, [r.symbol for r in rows])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("move on decision days relative to usual (log scale)")
    ax.plot([], [], "o-", color=EVENT, label="against all ordinary days (main analysis)")
    ax.plot([], [], "s-", color=ORDINARY, label="against its own recent days (matched)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=8)
    fig.suptitle("Effect sizes with 95% intervals (FX 2-day moves, crypto daily moves)", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    note(
        fig,
        "Ratio of medians: 1.2× means decision-day moves are 20% larger than usual. Bars: 95% bootstrap intervals, "
        "not corrected for the number of tests.",
    )
    save(fig, name)


def windows_chart(main_rows, window_rows, name: str) -> None:
    labels = ["baseline"] + [w.label for w in EXPLORATORY]
    symbols = sorted({r.symbol for r in window_rows})
    base = {r.symbol: r for r in main_rows if r.measure == "move"}
    fig, axes = plt.subplots(3, 4, figsize=(12, 7.5), sharey=True)
    for ax, symbol in zip(axes.flat, symbols, strict=True):
        by_window = {r.window: r for r in window_rows if r.symbol == symbol}
        rows = [base[symbol]] + [by_window[w] for w in labels[1:]]
        x = np.arange(len(rows))
        for xi, r in zip(x, rows, strict=True):
            low, high = r.effect_interval
            ax.plot([xi, xi], [low, high], color=EVENT, lw=2)
            ax.plot(xi, r.event_median / r.ordinary_median, "o", color=EVENT, ms=6, mec="white")
        ax.axhline(1, color=MUTED, lw=1.5, ls=(0, (6, 4)))
        ax.set_yscale("log")
        ax.set_yticks([0.5, 1, 2], ["0.5×", "1×", "2×"])
        ax.minorticks_off()
        ax.set_xticks(x, ["base"] + [w.label for w in EXPLORATORY], rotation=45, fontsize=7)
        ax.set_title(symbol, loc="left", fontsize=10)
        ax.grid(axis="x", visible=False)
    fig.suptitle(
        "Effect by event window: decision days relative to ordinary days, with 95% intervals",
        x=0.01,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout()
    note(
        fig,
        "Baseline: FX (0, +1), crypto (0, 0). Window (-a, +b): move from day -a-1 to day +b. Windows of one instrument "
        "overlap and are not independent confirmations. Exploratory; none is below 5% after Holm (60 tests).",
    )
    save(fig, name)


def p_values_chart(main_rows, name: str) -> None:
    rows = sorted(main_rows, key=lambda r: r.p)
    fig, ax = plt.subplots(figsize=(7.5, 5.6))
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows, strict=True):
        ax.plot([r.p, r.p_holm], [yi, yi], color=GRID, lw=2, zorder=1)
        ax.plot(r.p, yi, "o", color=EVENT, ms=7, mec="white", zorder=2)
        ax.plot(r.p_holm, yi, "s", color=ORDINARY, ms=6, mec="white", zorder=2)
    ax.axvline(0.05, color=MUTED, lw=1.5, ls=(0, (6, 4)))
    ax.text(0.05, len(rows) - 0.3, " 0.05", color=MUTED, fontsize=8)
    ax.set_xscale("log")
    ax.set_xlim(0.003, 1.15)
    ax.set_xticks([0.005, 0.01, 0.05, 0.1, 0.5, 1], ["0.005", "0.01", "0.05", "0.1", "0.5", "1"])
    ax.minorticks_off()
    ax.set_yticks(y, [f"{r.symbol} {'move' if r.measure == 'move' else 'volume'}" for r in rows], fontsize=8)
    ax.grid(axis="y", visible=False)
    ax.plot([], [], "o", color=EVENT, label="p before correction")
    ax.plot([], [], "s", color=ORDINARY, label="p after Holm (17 tests)")
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.1), ncol=2, fontsize=8)
    ax.set_xlabel("p-value (log scale)")
    ax.set_title("Main analysis: p-values before and after correcting for 17 tests", loc="left")
    note(fig, "Holm keeps the chance of any false finding among the 17 tests at 5%. None ends below 0.05.")
    save(fig, name)


def event_time_chart(prices, classes, decisions, measures, name: str) -> None:
    pairs = [("EURUSD", "EUR/USD: one-fixing moves"), ("BTCUSDT", "BTC/USDT: daily moves (UTC days)")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, (symbol, title) in zip(axes, pairs, strict=True):
        crypto = classes[symbol] == "crypto"
        profile = event_time_profile(prices[symbol], decisions, calendar_steps=crypto)
        one_step = window_moves(prices[symbol], Window(0, 0), calendar_steps=crypto)
        _, ordinary = ecb_study.split(one_step, decisions)
        band = bootstrap.interval(bootstrap.block_medians(ordinary, np.random.default_rng(bootstrap.SEED)))
        ax.axhspan(100 * band[0], 100 * band[1], color=ORDINARY, alpha=0.18, lw=0)
        ax.axhline(100 * np.median(ordinary), color=ORDINARY, lw=1.5)
        ax.text(5.4, 100 * np.median(ordinary), " ordinary\n median", color=MUTED, fontsize=8, va="center")
        rng = np.random.default_rng(bootstrap.SEED)
        for k, values in profile.items():
            low, high = bootstrap.interval(bootstrap.medians(values, rng))
            ax.plot([k, k], [100 * low, 100 * high], color=EVENT, lw=2)
            ax.plot(k, 100 * np.median(values), "o", color=EVENT, ms=6, mec="white")
        ax.axvline(0, color=MUTED, lw=1, ls=(0, (6, 4)))
        ax.set_xticks(list(OFFSETS))
        ax.set_xlabel("TARGET days from the decision" if not crypto else "days from the decision")
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlim(-5.6, 6.6)
    axes[0].set_ylabel("median absolute move (%)")
    fig.suptitle("Moves around ECB decisions: median of 55 decisions per day, with 95% intervals", x=0.01, ha="left")
    fig.tight_layout()
    note(
        fig,
        "Blue: median move on each day around the decisions. Orange line and band: median move on ordinary days and "
        "its 95% block-bootstrap interval. FX day 0 is the 14:15 CET fixing on the decision day, about when the "
        "decision is published, so the FX reaction shows mostly at day +1. Decisions are on Thursdays: for BTC, days "
        "-5 and +2 are Saturdays and days -4 and +3 Sundays, when crypto moves less, whatever the ECB does.",
    )
    save(fig, name)


def surprise_chart(measures, decisions, surprises, rows, name: str) -> None:
    by_symbol = {r.symbol: r for r in rows if r.measure == "move"}
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.6), sharex=True)
    for ax, symbol, label in zip(axes, ("EURCHF", "EURUSD"), ("EUR/CHF", "EUR/USD"), strict=True):
        values = measures[(symbol, "move")]
        days = [d for d in decisions if d in values and ecb_study.SURPRISE in surprises.get(d, {})]
        x = [abs(surprises[d][ecb_study.SURPRISE]) for d in days]
        y = [values[d] * 100 for d in days]
        ax.plot(x, y, "o", color=EVENT, ms=6, mec="white", mew=0.8)
        r = by_symbol[symbol]
        ax.set_title(f"{label}: ρ {r.rho:+.2f}, Holm {r.p_holm:.3f} (n={r.n})", loc="left")
        ax.set_xlabel("|3-month OIS surprise| (basis points)")
    axes[0].set_ylabel("2-day move on the decision (%)")
    fig.suptitle("Surprise size and move size, one dot per ECB decision", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    note(
        fig,
        "Surprise: change of the 3-month OIS rate in the ECB's announcement window (EA-MPD, source: ECB; absolute "
        "values). ρ: Spearman rank correlation. EUR/CHF passes the correction but fails both checks fixed in advance "
        "(1-month surprise; without decisions next to a Fed announcement): a lead, not a finding.",
    )
    save(fig, name)


def hourly_chart(event_rows, placebo_rows, name: str) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.6), sharey=True)
    for ax, measure in zip(axes, ("range", "turnover"), strict=True):
        pairs = [(e, p) for e, p in zip(event_rows, placebo_rows, strict=True) if e.measure == measure]
        y = np.arange(len(pairs))[::-1]
        for yi, (e, p) in zip(y, pairs, strict=True):
            for row, offset, colour, marker in ((e, 0.15, EVENT, "o"), (p, -0.15, MUTED, "s")):
                ax.plot(row.effect_interval, [yi + offset] * 2, color=colour, lw=2)
                ax.plot(row.effect, yi + offset, marker, color=colour, ms=6, mec="white")
        ax.axvline(1, color=MUTED, lw=1.5, ls=(0, (6, 4)))
        ax.set_xscale("log")
        ticks = [0.75, 1, 1.25, 1.5]
        ax.set_xticks(ticks, [f"{t:g}×" for t in ticks])
        ax.minorticks_off()
        ax.set_yticks(y, [e.symbol for e, _ in pairs])
        ax.grid(axis="y", visible=False)
        ax.set_title(f"{measure} (3 hours)", loc="left")
        ax.set_xlabel("decision Thursdays relative to other Thursdays")
    handles = [
        axes[0].plot([], [], "o-", color=EVENT, label="13:00–16:00 Frankfurt (announcement)")[0],
        axes[0].plot([], [], "s-", color=MUTED, label="09:00–12:00 Frankfurt (placebo)")[0],
    ]
    fig.suptitle("Hourly crypto on ECB decision days, with 95% intervals", x=0.01, y=0.99, ha="left")
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 0.93), ncol=2, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.86), w_pad=2)
    note(
        fig,
        "Each Thursday is scaled by its 8 previous non-decision Thursdays in the same hours. None of the 10 "
        "announcement-hour tests passes the Holm correction; the five coins move together, so their common lean is "
        "weaker evidence than 10 separate results.",
    )
    save(fig, name)


def main() -> None:
    decisions = ecb_study.read_decision_days()
    with closing(psycopg2.connect(**db_params())) as conn:
        measures, classes, prices = ecb_study.read_measures(conn)
    days = [d for m in measures.values() for d in m]
    decisions = [d for d in decisions if min(days) <= d <= max(days)]
    main_rows = ecb_study.compare(measures, decisions, thursdays_only=False)
    window_rows = ecb_study.compare_windows(prices, classes, decisions)
    matched_rows = ecb_study.compare_matched(measures, prices, classes, decisions)

    distributions(
        measures,
        decisions,
        [("EURUSD", "move", "EUR/USD, 2-day move"), ("BTCUSDT", "move", "BTC/USDT, daily move")],
        "distributions_moves.png",
        "Moves on decision days and on ordinary days",
        "absolute move (%)",
        "The x axis ends at the 98th percentile of ordinary days.",
    )
    distributions(
        measures,
        decisions,
        [(s, "volume", s) for s in ("BTCUSDT", "ETHUSDT", "XRPUSDT")],
        "distributions_volume.png",
        "Crypto volume relative to the 30 days before: decision days and ordinary days",
        "log relative volume",
        "Relative volume is log(volume / median of the 30 days before): 0 = usual, +0.69 = double. Decisions are on "
        "Thursdays, while ordinary days include weekends, when volume is lower: that is why decision days have few "
        "very low values. The matched comparison uses weekdays only.",
    )
    forest(main_rows, matched_rows, "effects.png")
    windows_chart(main_rows, window_rows, "windows.png")
    p_values_chart(main_rows, "p_values.png")
    event_time_chart(prices, classes, decisions, measures, "event_time.png")
    if ea_mpd.PATH.exists():
        surprises = ea_mpd.read()
        rows = ecb_study.compare_surprise(measures, decisions, surprises, ecb_study.SURPRISE)
        surprise_chart(measures, decisions, surprises, rows, "surprise.png")
    if all((hourly.RAW / symbol).exists() for symbol in hourly.SYMBOLS):
        bars = {symbol: hourly.read(symbol) for symbol in hourly.SYMBOLS}
        hourly_chart(
            ecb_study.compare_hourly(bars, decisions, hourly.EVENT_HOURS),
            ecb_study.compare_hourly(bars, decisions, hourly.PLACEBO_HOURS),
            "hourly.png",
        )


if __name__ == "__main__":
    main()
