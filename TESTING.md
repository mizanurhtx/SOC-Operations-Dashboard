# Testing Report — SOC Operations Dashboard

Run `python -m pip install -r requirements-dev.txt` and `python -m pytest -q`. The current tests cover data preservation, schema errors, date boundaries, health and literal searches. The default generator uses 14 dates beginning November 18.

## Historical validation record

The sections below record an earlier version. See the current workflow for current results.

Verification date: **2026-12-01**. Environment: Linux, Python **3.12.3**, Flask 3.1.3, pytest 9.2.0. All results below are real output from commands run in this environment; nothing is invented.

## Test classification

| Feature | Status |
|---|---|
| Overview page (KPIs, severity chart, daily chart, top techniques) | Implemented and tested |
| Alerts page (table, severity/status filters, title/host search) | Implemented and tested |
| Alert detail page (fields, recommendation, timeline) | Implemented and tested |
| 404 for a missing alert id | Implemented and tested |
| Deterministic generator (same seed → same output) | Implemented and tested |
| Database seeding (200 alerts, events linked to real alerts) | Implemented and tested |
| GitHub Actions CI workflow | Implemented and tested — workflow runs pytest on every push to `main` and passed on GitHub (verified 2026-12-01) |
| Dockerfile | Written but **not built** — Docker is not installed in this environment (see below) |
| Screenshots | **Captured 2026-12-01** — Overview and alert-detail screenshots in `docs/images/` (see README §11) |

## pytest — 14 passed, 0 failed

Command: `.venv/bin/python -m pytest -v` (from the repository root)

```text
tests/test_dashboard.py::test_overview_returns_200_with_kpis PASSED
tests/test_dashboard.py::test_overview_contains_severity_chart PASSED
tests/test_dashboard.py::test_overview_contains_daily_chart PASSED
tests/test_dashboard.py::test_alerts_page_returns_200_with_table PASSED
tests/test_dashboard.py::test_filter_by_severity_critical PASSED
tests/test_dashboard.py::test_filter_by_status_closed PASSED
tests/test_dashboard.py::test_search_by_host PASSED
tests/test_dashboard.py::test_search_no_results_shows_message PASSED
tests/test_dashboard.py::test_alert_detail_returns_200_with_timeline PASSED
tests/test_dashboard.py::test_alert_detail_404_for_missing_id PASSED
tests/test_dashboard.py::test_generator_is_deterministic PASSED
tests/test_dashboard.py::test_generator_count_and_severities PASSED
tests/test_dashboard.py::test_seed_creates_200_alerts_and_events PASSED
tests/test_dashboard.py::test_alerts_anchored_to_fixed_window PASSED

14 passed in 0.94s
```

The original generator spanned 15 calendar dates. The current regression test enforces the 14 dates shown in the dashboard and caps event times at the anchor.

A second bug was found in review after the first report: the stored `event_count` column was a separate random value (3–18) while the timeline actually held 3–5 events, so the detail page showed a count its own timeline contradicted (e.g. "Related events: 16" above 3 timeline entries). The generator now sets `event_count` to the number of events actually generated, and `test_alert_detail_returns_200_with_timeline` asserts the displayed count equals the timeline entries shown. Fixing the generator changed the random stream, so every measured number below was re-measured from the fixed generator (seed 42) and this report updated to match.

## Generator determinism — confirmed

```bash
python tools/generate_alerts.py --db /tmp/det1.db
# Seeded /tmp/det1.db with 200 alerts (seed=42).
python tools/generate_alerts.py --db /tmp/det2.db
# Seeded /tmp/det2.db with 200 alerts (seed=42).
cmp /tmp/det1.db /tmp/det2.db
# (no output — files are byte-identical)
```

Seeded database contents (seed 42, measured with SQLite queries):

| Measure | Value |
|---|---|
| Alerts | 200 |
| Timeline events | 791 |
| By severity | Critical 51, High 71, Medium 71, Low 7 |
| By status | Open 68, Investigating 56, Contained 30, Closed 46 |
| Closed alerts with a recorded resolution time | 46 of 46 |
| Orphan events (event with no matching alert) | 0 |
| Alerts where stored `event_count` differs from the actual timeline length | 0 |
| Date range of `first_seen` | 2026-11-17 to 2026-12-01 |

## Live server checks — curl

Server started with `python app.py` (Flask dev server, `http://127.0.0.1:5000`). Each URL was fetched with curl and the status code recorded from the server log:

| URL | Status | Notes |
|---|---|---|
| `/` | 200 | Page contains "Total alerts" and both SVG charts |
| `/alerts` | 200 | Table renders |
| `/alerts?severity=Critical` | 200 | Only Critical rows |
| `/alerts?status=Closed` | 200 | Only Closed rows |
| `/alerts?q=WS-` | 200 | Host search returns matches |
| `/alerts/1` | 200 | Page contains "Alert #1" and the timeline |
| `/alerts/99999` | 404 | Missing alert id, as designed |
| `/static/style.css` | 200 | Stylesheet serves |

Overview KPIs as served on 2026-12-01 (seed 42):

| KPI | Value |
|---|---|
| Total alerts | 200 |
| Open / investigating | 124 |
| Open by severity | Critical 30, High 47, Medium 42, Low 5 |
| Alerts in last 24h | 14 |
| Median time to close | 43.5 hours |
| Top techniques | T1021.001 (18), T1021.002 (16), T1110.001 (15), T1048 (14), T1204.002 (14) |

## Not verified in this environment

- **Docker build:** `docker` is not installed (`which docker` returns nothing), so `docker build` was not run. The Dockerfile is written from the Docker reference and follows the same pattern as the app's local run (`python app.py`, `HOST=0.0.0.0`), but the image has not been built or started anywhere. Do not claim otherwise.
