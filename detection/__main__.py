"""Score all days, save the alerts and print a summary: python -m detection"""

from __future__ import annotations

from contextlib import closing
from itertools import groupby

import psycopg2

from detection.alerts import LIMIT, find_alerts, is_unusual, save
from detection.scores import DayScore, read_observations, score_observations
from ingestion.config import SCHEMA_FILE, db_params


def print_summary(scores: list[DayScore]) -> None:
    print(f"Days with a score beyond +/-{LIMIT}\n{'symbol':<9}{'scored':>7}{'price':>8}{'%':>6}{'volume':>8}{'%':>6}")
    for symbol, group in groupby(scores, key=lambda s: s.observation.symbol):
        days = list(group)
        line = f"{symbol:<9}{sum(d.price_move is not None for d in days):>7}"
        for kind in ("price_move", "volume"):
            found = [getattr(d, kind) for d in days if getattr(d, kind)]
            hits = sum(map(is_unusual, found))
            line += f"{hits:>8}{100 * hits / len(found):>6.1f}" if found else f"{'-':>8}{'-':>6}"
        print(line)


def main() -> None:
    with closing(psycopg2.connect(**db_params())) as conn:
        with conn, conn.cursor() as cur:
            cur.execute(SCHEMA_FILE.read_text())
        scores = score_observations(read_observations(conn))
        alerts = find_alerts(scores)
        with conn:
            save(conn, alerts)
    print_summary(scores)
    print(f"\nSaved {len(alerts)} alerts to fact_alert (a day can be unusual in both price and volume)")


if __name__ == "__main__":
    main()
