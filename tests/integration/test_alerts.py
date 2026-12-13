from datetime import date

from detection.alerts import find_alerts, save
from detection.scores import score_observations
from ingestion import db
from tests.unit.test_scores import series


def test_saving_again_replaces_old_alerts(conn):
    db.prepare(conn, date(2026, 1, 1), date(2026, 12, 31))
    alerts = find_alerts(score_observations(series("AAAUSDT", -0.5, 500.0)))
    with conn.cursor() as cur:
        for expected in (alerts, alerts, []):
            save(conn, expected)
            cur.execute("select explanation from fact_alert")
            assert cur.fetchall() == [(a.explanation,) for a in expected]
