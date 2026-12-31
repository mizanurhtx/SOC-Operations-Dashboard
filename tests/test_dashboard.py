"""Tests for the SOC Operations Dashboard.

Run from the repository root with the virtual environment active:

    python -m pytest -v

Each test builds a fresh app against a temporary database seeded with the
deterministic generator (seed 42), so tests never touch alerts.db and
never depend on the day they run.
"""

import re
import sqlite3

import pytest

from app import create_app
from tools.generate_alerts import ANCHOR, generate_alerts, seed_db


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(db_path=str(db_path))
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_overview_returns_200_with_kpis(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"SOC Operations Dashboard" in r.data
    assert b"Total alerts" in r.data
    assert b"200" in r.data  # seeded alert count


def test_overview_contains_severity_chart(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"<svg" in r.data
    assert b"Alerts by severity" in r.data
    assert b"Critical" in r.data


def test_overview_contains_daily_chart(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Alerts by day" in r.data


def test_alerts_page_returns_200_with_table(client):
    r = client.get("/alerts")
    assert r.status_code == 200
    assert b"<table>" in r.data
    assert b"Malware detected" in r.data


def test_filter_by_severity_critical(client):
    r = client.get("/alerts?severity=Critical")
    assert r.status_code == 200
    # Only Critical rows: a High-severity title must not appear.
    assert b"Brute force against the VPN gateway" not in r.data
    assert b"Mass file encryption detected" in r.data or b"Malware detected" in r.data


def test_filter_by_status_closed(client):
    r = client.get("/alerts?status=Closed")
    assert r.status_code == 200
    assert b"Closed" in r.data
    # No Open or Investigating rows should be listed (check the table
    # cells, not the filter dropdown, which also contains those words).
    assert b"<td>Open</td>" not in r.data
    assert b"<td>Investigating</td>" not in r.data


def test_search_by_host(client):
    # Find a host that exists in the seeded data, then search for it.
    conn = sqlite3.connect(client.application.config["DB_PATH"])
    host = conn.execute("SELECT host FROM alerts LIMIT 1").fetchone()[0]
    conn.close()
    r = client.get("/alerts?q=" + host)
    assert r.status_code == 200
    assert host.encode() in r.data


def test_search_no_results_shows_message(client):
    r = client.get("/alerts?q=zzz-no-such-host-zzz")
    assert r.status_code == 200
    assert b"No alerts match" in r.data


def test_alert_detail_returns_200_with_timeline(client):
    r = client.get("/alerts/1")
    assert r.status_code == 200
    assert b"Alert #1" in r.data
    assert b"Timeline" in r.data
    assert b"Recommended next step" in r.data
    assert b"MITRE" in r.data
    # The "Related events" count must match the timeline entries shown —
    # a count the timeline contradicts is a data bug, not a display quirk.
    shown = int(re.search(rb"Related events</th><td>(\d+)</td>", r.data).group(1))
    entries = len(re.findall(rb"<li><strong>", r.data))
    assert shown == entries


def test_alert_detail_404_for_missing_id(client):
    r = client.get("/alerts/99999")
    assert r.status_code == 404


def test_generator_is_deterministic():
    first, first_events = generate_alerts(seed=42, count=200)
    second, second_events = generate_alerts(seed=42, count=200)
    assert first == second
    assert first_events == second_events


def test_generator_count_and_severities():
    alerts, _ = generate_alerts(seed=42, count=200)
    assert len(alerts) == 200
    severities = {a["severity"] for a in alerts}
    assert severities == {"Critical", "High", "Medium", "Low"}
    assert all(a["technique"].startswith("T") for a in alerts)
    assert all(a["first_seen"] <= a["last_seen"] for a in alerts)


def test_seed_creates_200_alerts_and_events(tmp_path):
    db_path = str(tmp_path / "seeded.db")
    n = seed_db(db_path, seed=42, count=200)
    assert n == 200
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 200
    assert conn.execute("SELECT COUNT(*) FROM events").fetchone()[0] > 200
    # Every event belongs to a real alert.
    orphan = conn.execute(
        "SELECT COUNT(*) FROM events WHERE alert_id NOT IN "
        "(SELECT id FROM alerts)"
    ).fetchone()[0]
    assert orphan == 0
    conn.close()


def test_alerts_anchored_to_fixed_window(client):
    conn = sqlite3.connect(client.application.config["DB_PATH"])
    earliest = conn.execute("SELECT MIN(first_seen) FROM alerts").fetchone()[0]
    latest = conn.execute("SELECT MAX(first_seen) FROM alerts").fetchone()[0]
    conn.close()
    assert earliest >= "2026-11-18"
    assert latest <= ANCHOR.isoformat(timespec="seconds")


def test_existing_data_survives_reseed_and_startup(tmp_path):
    path = tmp_path / "alerts.db"
    seed_db(path, count=3)
    with pytest.raises(ValueError, match="already contains"):
        seed_db(path)
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT count(*) FROM alerts").fetchone()[0] == 3
        conn.execute("DELETE FROM events")
        conn.execute("DELETE FROM alerts")
    create_app(str(path))
    assert conn.execute("SELECT count(*) FROM alerts").fetchone()[0] == 0
    conn.close()


def test_unrelated_database_is_untouched(tmp_path):
    path = tmp_path / "other.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE events (data TEXT)")
        conn.execute("INSERT INTO events VALUES ('original')")
    conn.close()
    before = path.read_bytes()
    with pytest.raises(RuntimeError, match="DB_PATH"):
        create_app(str(path))
    assert path.read_bytes() == before
    with pytest.raises(ValueError):
        seed_db(path, count=0)


def test_bounded_calendar_window():
    alerts, events = generate_alerts(count=1000)
    assert len({a["first_seen"][:10] for a in alerts}) == 14
    assert max(e["ts"] for e in events) <= ANCHOR.isoformat()


def test_user_technique_literal_search_and_health(client):
    assert client.get("/healthz").json == {"status": "ok"}
    sample = generate_alerts()[0][0]
    for field in ("username", "technique"):
        result = client.get("/alerts", query_string={"q": sample[field].upper()})
        assert sample[field].encode() in result.data
    assert b"No alerts match" in client.get("/alerts?q=%25").data
