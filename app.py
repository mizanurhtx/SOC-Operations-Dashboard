"""SOC Operations Dashboard — a small Flask app for working a queue of
synthetic security alerts.

Run it:

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    pip install -r requirements-dev.txt   # only needed for the tests
    python app.py

Then open http://127.0.0.1:5000. The SQLite database (alerts.db) is
created and seeded on first run if it does not exist. All data is
synthetic — see tools/generate_alerts.py and the footer on every page.

This is a demo for a portfolio, not a production system: single user,
no authentication, no live ingestion. See README.md, Limitations.
"""

import os
import sqlite3
import statistics
import sys
from datetime import datetime, timedelta

from flask import Flask, abort, g, render_template, request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools.generate_alerts import ANCHOR, seed_db  # noqa: E402

SEVERITIES = ["Critical", "High", "Medium", "Low"]
STATUSES = ["Open", "Investigating", "Contained", "Closed"]
SEVERITY_COLOURS = {
    "Critical": "#b91c1c",
    "High": "#ea580c",
    "Medium": "#ca8a04",
    "Low": "#15803d",
}


def get_db_path(app):
    return app.config.get("DB_PATH") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "alerts.db"
    )


def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_db(app):
    """Initialize only a new database. Refuse an incompatible existing file."""
    db_path = get_db_path(app)
    if not os.path.exists(db_path) or os.path.getsize(db_path) == 0:
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        seed_db(db_path)
        app.logger.info("Seeded database at %s", db_path)
    conn = connect(db_path)
    try:
        conn.execute("SELECT id, title, severity, status, host, username, source_ip, "
                     "technique, tactic, first_seen, last_seen, event_count, description, "
                     "recommendation, resolved_hours FROM alerts LIMIT 0")
        conn.execute("SELECT id, alert_id, ts, message FROM events LIMIT 0")
    except sqlite3.Error as exc:
        raise RuntimeError("Cannot read dashboard schema. Check DB_PATH or use a fresh file.") from exc
    finally:
        conn.close()


def severity_chart(counts):
    """Horizontal bar chart, one bar per severity. Returns an SVG string."""
    total = sum(counts.values()) or 1
    rows = []
    y = 14
    for sev in SEVERITIES:
        n = counts.get(sev, 0)
        width = max(1, int(320 * n / total)) if n else 0
        rows.append(
            '<text x="0" y="{}" font-size="13">{}</text>'.format(y + 4, sev)
        )
        if n:
            rows.append(
                '<rect x="70" y="{}" width="{}" height="16" fill="{}"/>'.format(
                    y - 6, width, SEVERITY_COLOURS[sev]
                )
            )
        rows.append(
            '<text x="{}" y="{}" font-size="13">{}</text>'.format(
                78 + width, y + 4, n
            )
        )
        y += 30
    height = y + 4
    return (
        '<svg width="460" height="{}" role="img" '
        'aria-label="Alerts by severity">'.format(height)
        + "".join(rows)
        + "</svg>"
    )


def daily_chart(days):
    """Vertical bar chart, one bar per day (oldest to newest)."""
    labels = sorted(days)
    top = max(days.values()) or 1
    bar_w, gap = 22, 8
    width = len(labels) * (bar_w + gap) + gap
    height = 170
    parts = ['<svg width="{}" height="{}" role="img" '
             'aria-label="Alerts by day">'.format(width, height)]
    x = gap
    for label in labels:
        n = days[label]
        bar_h = max(1, int(120 * n / top)) if n else 0
        parts.append(
            '<rect x="{}" y="{}" width="{}" height="{}" fill="#2563eb">'
            '<title>{} — {} alerts</title></rect>'.format(
                x, 140 - bar_h, bar_w, bar_h, label, n
            )
        )
        parts.append(
            '<text x="{}" y="160" font-size="10" text-anchor="middle">{}</text>'
            .format(x + bar_w // 2, label[5:])
        )
        x += bar_w + gap
    parts.append("</svg>")
    return "".join(parts)


def create_app(db_path=None):
    app = Flask(__name__)
    if db_path:
        app.config["DB_PATH"] = db_path
    elif os.environ.get("DB_PATH"):
        # Lets Docker (or any deployment) point the database at a mounted
        # volume, e.g. DB_PATH=/app/data/alerts.db.
        app.config["DB_PATH"] = os.environ["DB_PATH"]

    @app.before_request
    def _open_db():
        g.db = connect(get_db_path(app))

    @app.teardown_request
    def _close_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.get("/healthz")
    def health():
        try:
            g.db.execute("SELECT id FROM alerts LIMIT 1")
            g.db.execute("SELECT id FROM events LIMIT 1")
        except sqlite3.Error:
            return {"status": "unavailable"}, 503
        return {"status": "ok"}

    @app.route("/")
    def overview():
        db = g.db
        total = db.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        open_count = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE status IN ('Open','Investigating')"
        ).fetchone()[0]
        by_sev = {
            r["severity"]: r["n"]
            for r in db.execute(
                "SELECT severity, COUNT(*) AS n FROM alerts "
                "WHERE status IN ('Open','Investigating') GROUP BY severity"
            )
        }
        last_24h = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE first_seen >= ?",
            ((ANCHOR - timedelta(hours=24)).isoformat(timespec="seconds"),),
        ).fetchone()[0]
        resolved = [
            r["resolved_hours"]
            for r in db.execute(
                "SELECT resolved_hours FROM alerts WHERE status='Closed' "
                "AND resolved_hours IS NOT NULL"
            )
            if r["resolved_hours"] is not None
        ]
        median_close = round(statistics.median(resolved), 1) if resolved else None
        top_techniques = db.execute(
            "SELECT technique, tactic, COUNT(*) AS n FROM alerts "
            "GROUP BY technique, tactic ORDER BY n DESC LIMIT 5"
        ).fetchall()
        daily = {
            r["day"]: r["n"]
            for r in db.execute(
                "SELECT substr(first_seen, 1, 10) AS day, COUNT(*) AS n "
                "FROM alerts GROUP BY day"
            )
        }
        # Fill missing days so the chart covers the full 14-day window.
        for i in range(14):
            day = (ANCHOR - timedelta(days=13 - i)).date().isoformat()
            daily.setdefault(day, 0)
        return render_template(
            "overview.html",
            total=total,
            open_count=open_count,
            by_sev=by_sev,
            last_24h=last_24h,
            median_close=median_close,
            top_techniques=top_techniques,
            severity_svg=severity_chart(by_sev),
            daily_svg=daily_chart(daily),
        )

    @app.route("/alerts")
    def alerts():
        db = g.db
        severity = request.args.get("severity", "")
        status = request.args.get("status", "")
        q = request.args.get("q", "").strip()
        where = []
        params = []
        if severity in SEVERITIES:
            where.append("severity = ?")
            params.append(severity)
        if status in STATUSES:
            where.append("status = ?")
            params.append(status)
        if q:
            where.append("(instr(lower(title), lower(?)) > 0 OR instr(lower(host), lower(?)) > 0 "
                         "OR instr(lower(username), lower(?)) > 0 OR instr(lower(technique), lower(?)) > 0)")
            params.extend([q] * 4)
        sql = (
            "SELECT id, title, severity, status, host, username, technique, "
            "first_seen FROM alerts"
        )
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY first_seen DESC"
        rows = db.execute(sql, params).fetchall()
        return render_template(
            "alerts.html",
            rows=rows,
            severity=severity,
            status=status,
            q=q,
            severities=SEVERITIES,
            statuses=STATUSES,
        )

    @app.route("/alerts/<int:alert_id>")
    def alert_detail(alert_id):
        db = g.db
        alert = db.execute(
            "SELECT * FROM alerts WHERE id = ?", (alert_id,)
        ).fetchone()
        if alert is None:
            abort(404)
        events = db.execute(
            "SELECT ts, message FROM events WHERE alert_id = ? ORDER BY ts",
            (alert_id,),
        ).fetchall()
        return render_template(
            "alert_detail.html", alert=alert, events=events
        )

    ensure_db(app)
    return app


if __name__ == "__main__":
    app = create_app()
    # Bind 127.0.0.1 locally; set HOST=0.0.0.0 when running in Docker.
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=5000, debug=False)
