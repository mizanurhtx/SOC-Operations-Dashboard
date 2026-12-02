# SOC Operations Dashboard

A small Flask web app for working a queue of security alerts: an overview with KPIs and charts, a filterable alerts table, and a detail page per alert with a timeline. It runs locally against a SQLite database seeded with synthetic data.

## 1. Overview

A SOC lives in its queue. This project is the queue: 200 synthetic alerts across 14 days, with severity, status, host, user, MITRE ATT&CK technique, and a short event timeline per alert. The point is to show the working surface of a SOC — triage, filter, drill into one alert — rather than another document describing one.

## 2. Problem Statement

The other projects in this portfolio describe SOC work (playbooks, detections, investigations). None of them lets you click through it. This project closes that gap with a running app: the same alert types the playbooks and Sigma rules cover, presented the way an analyst would actually see them.

## 3. Objectives

- Provide a working alert queue an analyst can filter and drill into.
- Generate the data deterministically so the same seed always produces the same database.
- Keep the stack small: Flask, Jinja2, SQLite, one CSS file, no JavaScript frameworks, no external CDNs.
- Prove the app works with automated tests and recorded curl checks.

## 4. Key Features

| Page | What it does |
|---|---|
| Overview (`/`) | KPIs: total alerts, open/investigating, alerts in last 24h, median time to close. Open alerts by severity (server-side SVG bar chart), top 5 MITRE techniques, alerts per day (server-side SVG bar chart). |
| Alerts (`/alerts`) | Table of all alerts. Filter by severity and status, search by title or host. |
| Alert detail (`/alerts/<id>`) | Full alert fields (host, user, source IP, technique, tactic, timestamps, time to close), what happened, recommended next step, and a timeline of that alert's events. |

## 5. Technical Architecture

```mermaid
flowchart LR
    A[tools/generate_alerts.py] -->|seed, deterministic| B[(alerts.db — SQLite)]
    B --> C[app.py — Flask]
    C --> D[Jinja templates]
    D --> E[Browser: overview / alerts / detail]
    F[pytest] --> C
```

- `tools/generate_alerts.py` builds 200 alerts from 20 alert templates (real MITRE technique IDs) with a fixed seed and a fixed date anchor, so the database is reproducible.
- `app.py` is a Flask app factory (`create_app`). Routes query SQLite with parameterized SQL only. Charts are SVG strings built in Python — no chart library, no JavaScript.
- `templates/` are Jinja2; `static/style.css` is the only stylesheet. Nothing is loaded from a CDN.

## 6. Technology Stack

- Python 3.10+ (developed and tested on Python 3.12.3)
- Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6 (see `requirements.txt`, all pinned)
- SQLite 3 (standard library `sqlite3`) — no separate database server
- pytest 9.2.0 (development only)
- GitHub Actions for CI (pytest)

## 7. Repository Structure

```text
SOC-Operations-Dashboard/
├── app.py                  # Flask app: routes, KPIs, SVG charts
├── tools/
│   └── generate_alerts.py  # deterministic synthetic data generator + seeder
├── templates/              # base, overview, alerts, alert_detail (Jinja2)
├── static/style.css        # the only stylesheet
├── tests/test_dashboard.py # pytest suite (14 tests)
├── Dockerfile
├── .github/workflows/ci.yml
├── pyproject.toml
├── requirements.txt  requirements-dev.txt
├── README.md  SOURCES.md  TESTING.md  CHANGELOG.md  SECURITY.md  CONTRIBUTING.md
└── LICENSE
```

`alerts.db` is created on first run and is gitignored — it is generated data, not source.

## 8. Installation Instructions

### Windows (PowerShell)

```powershell
git clone https://github.com/mizanurhtx/SOC-Operations-Dashboard.git
cd SOC-Operations-Dashboard
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

### Linux / macOS

```bash
git clone https://github.com/mizanurhtx/SOC-Operations-Dashboard.git
cd SOC-Operations-Dashboard
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

No API keys, no paid services, no network access needed at runtime.

## 9. Configuration Instructions

There is no config file. Two things can be changed:

- `python tools/generate_alerts.py --db alerts.db --count 200 --seed 42` — rebuild the database with a different alert count or seed. Default seed is 42.
- `HOST` environment variable — the dev server binds `127.0.0.1` by default; set `HOST=0.0.0.0` to expose it on the network (the Dockerfile does this).
- `DB_PATH` environment variable — path to the SQLite database file (default `alerts.db` next to `app.py`). Set it to a mounted volume path, e.g. `DB_PATH=/app/data/alerts.db`, to keep the data across container restarts.

## 10. Usage Examples

```bash
# Start the app (seeds alerts.db on first run)
python app.py
# Open http://127.0.0.1:5000

# Rebuild the database from scratch
python tools/generate_alerts.py --db alerts.db --seed 42
# Seeded alerts.db with 200 alerts (seed=42).

# Run the tests
python -m pytest -v
```

Try on the Alerts page: filter `severity=Critical`, filter `status=Closed`, or search `WS-` to see host search. Click any alert title to open its detail page and timeline.

## 11. Screenshots

Captured 2026-12-01 from the app running locally (`python app.py`, seeded with the 200 synthetic alerts). No mockups — these are the real pages.

![Alert queue overview](docs/images/alert-queue.png)

*Overview page — the alert queue at a glance: 200 total alerts, 124 open / investigating, 14 in the last 24h, 43.5h median time to close, severity breakdown, and the top MITRE ATT&CK techniques.*

![Alert detail page](docs/images/alert-detail.png)

*Alert detail page (Alert #1, "Phishing email link clicked by user") — severity, status, host, user, source IP, MITRE technique, related-event count, and the event timeline.*

Step-by-step walkthrough with a 2-minute demo script: [docs/demonstrations/dashboard-walkthrough.md](docs/demonstrations/dashboard-walkthrough.md). It also documents the one step the app does not do — recording an investigation outcome (no status-change function exists yet).

## 12. Testing Instructions

```bash
python -m pytest -v        # 14 tests
```

Results as of 2026-12-01: **14 passed, 0 failed**. Full output, curl checks of every page, and the determinism check are in [TESTING.md](TESTING.md).

![pytest output — 14 passed](docs/images/tests.png)

## 13. Security Considerations

- All queries use parameterized SQL; user input from the filter form never goes into a query string unescaped.
- Flask `debug` is off and the dev server binds `127.0.0.1` by default.
- No authentication is built in — this is a local demo, not a multi-user system. Do not expose it to the internet as-is; put it behind a reverse proxy with auth if you deploy it.
- All data is synthetic: hostnames are invented, external IPs are from the RFC 5737 documentation ranges, usernames are invented. Nothing real is stored.
- See [SECURITY.md](SECURITY.md) for the vulnerability-reporting process.

## 14. Known Limitations

- **Synthetic data only.** The 200 alerts are generated, not ingested from a SIEM. The severity mix is weighted toward High/Critical on purpose so the demo has material to show; a production queue would have far more Low alerts.
- **Single user, no auth.** Anyone who can reach the server sees everything. There is no login, no roles, and no audit log.
- **No live ingestion.** Alerts only change when the generator is re-run. There is no connector to a SIEM, EDR, or ticketing system.
- **Development server.** Flask's built-in server is used; for real use, run it behind Gunicorn or uWSGI.
- **Fixed date anchor.** Alert timestamps are anchored to 2026-12-01 so the data is deterministic. The "last 24h" KPI is measured against that anchor, not the current time.
- **Docker image not built here.** Docker is not installed in the build environment, so the Dockerfile was written but its build was not run — see [TESTING.md](TESTING.md).

## 15. Future Development Roadmap

- "Assign to me" and status-change actions (POST with CSRF protection) so the queue is writable, not read-only.
- CSV export of the filtered alert list.
- A real ingestion path: accept alerts as JSON and insert them, instead of only generating them.
- Pagination on the Alerts table for queues larger than a few hundred rows.
- Gunicorn in the Dockerfile instead of the Flask dev server.

## 16. References

See [SOURCES.md](SOURCES.md) for the full source table (Flask, Jinja2, SQLite, MITRE ATT&CK, NIST SP 800-61 Rev. 3, RFC 5737).

## 17. License Information

MIT License — see [LICENSE](LICENSE).

## 18. Status

| Area | Status |
|---|---|
| Implementation | Implemented and tested |
| Tests | 14 passed (2026-12-01, Python 3.12.3) |
| Live checks | All pages return 200 via curl; 404 for a missing alert |
| CI | Workflow defined in `.github/workflows/ci.yml` — passing on GitHub (verified 2026-12-01) |
| Docker | Dockerfile written; image not built (Docker not installed in the build environment) |
| Screenshots | Captured 2026-12-01 — see [Screenshots](#11-screenshots) |
