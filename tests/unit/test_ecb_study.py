from datetime import date, timedelta
from math import log

import numpy as np
import pytest

from analysis import ecb_study as s

D = date(2026, 1, 1)


def test_decision_file_has_the_55_scheduled_thursdays():
    days = s.read_decision_days()
    assert len(days) == 55 and len(set(days)) == 55
    assert all(d.isoweekday() == 4 for d in days)
    assert date(2020, 3, 18) not in days  # the unscheduled PEPP announcement is excluded


def test_fx_move_spans_the_fixing_before_and_after():
    rates = [(D, 1.0), (D + timedelta(1), 1.5), (D + timedelta(2), 1.1)]
    moves = s.fx_two_day_moves(rates)
    assert moves == {D + timedelta(1): pytest.approx(log(1.1))}  # the middle value plays no part


def test_crypto_move_skips_gaps():
    closes = [(D, 100.0), (D + timedelta(1), 110.0), (D + timedelta(3), 99.0)]
    assert s.crypto_moves(closes) == {D + timedelta(1): pytest.approx(log(1.1))}


def test_relative_volume_uses_only_earlier_days():
    volumes = [(D + timedelta(i), 10.0) for i in range(30)] + [(D + timedelta(30), 20.0), (D + timedelta(31), 10.0)]
    out = s.relative_volumes(volumes)
    assert out[D + timedelta(30)] == pytest.approx(log(2))
    assert out[D + timedelta(31)] == pytest.approx(0)  # the spike before does not change the median of 30 days
    assert D + timedelta(29) not in out


def test_split_keeps_ordinary_days_away_from_decisions():
    measure = {D + timedelta(i): float(i) for i in range(20)}
    decision = D + timedelta(10)  # 2026-01-11, a Sunday
    events, ordinary = s.split(measure, [decision])
    assert list(events) == [10.0]
    assert not set(ordinary) & {8.0, 9.0, 10.0, 11.0, 12.0} and len(ordinary) == 15
    _, thursdays = s.split(measure, [decision], thursdays_only=True)
    assert all((D + timedelta(int(v))).isoweekday() == 4 for v in thursdays)


def test_reference_p_small_when_events_are_larger_and_large_when_not():
    rng = np.random.default_rng(0)
    ordinary = rng.normal(0, 1, 2000)
    assert s.reference_p(np.full(30, 3.0), ordinary, np.random.default_rng(1)) < 0.001
    assert s.reference_p(np.full(30, -3.0), ordinary, np.random.default_rng(1)) > 0.99


def test_holm_by_hand():
    # sorted 0.01, 0.02, 0.04 -> 3*0.01=0.03, 2*0.02=0.04, 1*0.04=0.04
    assert s.holm([0.04, 0.01, 0.02]) == pytest.approx([0.04, 0.03, 0.04])
    assert s.holm([0.5, 0.6]) == pytest.approx([1.0, 1.0])  # capped, never decreasing


def test_report_keeps_method_and_discussion(tmp_path):
    report = tmp_path / "study.md"
    report.write_text("# Study\n\nmethod\n\n## Results\n\nold\n\n## Discussion\n\nmine\n")
    s.write_report("## Results\n\nnew\n", report)
    assert report.read_text() == "# Study\n\nmethod\n\n## Results\n\nnew\n\n## Discussion\n\nmine\n"


def test_fed_announcement_on_the_day_or_the_day_before_counts(tmp_path):
    from datetime import date

    path = tmp_path / "fomc.csv"
    path.write_text("date,source\n2023-02-01,x\n2023-03-22,x\n")
    decisions = [date(2023, 2, 2), date(2023, 3, 16), date(2023, 3, 22)]
    assert s.fomc_overlaps(decisions, path) == {date(2023, 2, 2), date(2023, 3, 22)}


def test_surprise_comparison_uses_only_covered_decisions():
    from datetime import date, timedelta

    days = [date(2021, 1, 7) + timedelta(weeks=i) for i in range(12)]
    measures = {("EURUSD", "move"): {d: float(i) for i, d in enumerate(days)}}
    surprises = {d: {"OIS_3M": -float(i)} for i, d in enumerate(days[:10])}  # |surprise| rises with the move
    (row,) = s.compare_surprise(measures, days, surprises, "OIS_3M", draws=500)
    assert row.n == 10
    assert row.rho == pytest.approx(1.0)
    assert row.p < 0.01
