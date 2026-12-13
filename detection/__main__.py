"""Print how often the baseline finds something unusual: python -m detection"""

from __future__ import annotations

from contextlib import closing
from itertools import groupby

import psycopg2

from detection.scores import read_rows, score_rows
from ingestion.config import db_params

LIMIT = 3.5  # common rule of thumb for robust z-scores; set before looking at any labelled events


def main() -> None:
    with closing(psycopg2.connect(**db_params())) as conn:
        scores = score_rows(read_rows(conn))
    print(f"Days with a score beyond +/-{LIMIT}\n{'symbol':<9}{'scored':>7}{'return':>8}{'%':>6}{'volume':>8}{'%':>6}")
    for symbol, group in groupby(scores, key=lambda s: s.symbol):
        days = list(group)
        line = f"{symbol:<9}{sum(d.return_score is not None for d in days):>7}"
        for kind in ("return_score", "volume_score"):
            values = [getattr(d, kind) for d in days if getattr(d, kind) is not None]
            hits = sum(abs(v) > LIMIT for v in values)
            line += f"{hits:>8}{100 * hits / len(values):>6.1f}" if values else f"{'-':>8}{'-':>6}"
        print(line)


if __name__ == "__main__":
    main()
