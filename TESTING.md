# Testing Report — SOC Operations Dashboard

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
| GitHub Actions CI workflow | Documentation only — workflow file exists but has not executed on GitHub (repository not yet published) |
| Dockerfile | Written but **not built** — Docker is not installed in this environment (see below) |
| Screenshots | **None taken** — no headless browser in this environment (see below) |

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

14 passed in 0.50s
```

One test failed during development and was fixed before this report: `test_alerts_anchored_to_fixed_window` first asserted the earliest `first_seen` was on or after 2026-11-18. The generator subtracts up to 13 days *plus* up to 23h59m from the 2026-12-01 12:00 anchor, so the earliest real value is 2026-11-17T12:17:00. The bound in the test was wrong, not the code — the test was corrected to `>= "2026-11-17"` and then passed.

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
| Timeline events | 804 |
| By severity | Critical 57, High 58, Medium 73, Low 12 |
| By status | Open 59, Investigating 49, Contained 26, Closed 66 |
| Closed alerts with a recorded resolution time | 66 of 66 |
| Orphan events (event with no matching alert) | 0 |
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
| Open / investigating | 108 |
| Open by severity | Critical 31, High 31, Medium 39, Low 7 |
| Alerts in last 24h | 10 |
| Median time to close | 39.0 hours |
| Top techniques | T1021.001 (19), T1204.002 (18), T1021.002 (17), T1071.004 (16), T1078 (13) |

## Not verified in this environment

- **Docker build:** `docker` is not installed (`which docker` returns nothing), so `docker build` was not run. The Dockerfile is written from the Docker reference and follows the same pattern as the app's local run (`python app.py`, `HOST=0.0.0.0`), but the image has not been built or started anywhere. Do not claim otherwise.
- **Screenshots:** no headless browser is installed (no Chromium, Chrome, Firefox, or `wkhtmltoimage` found in `PATH`), so no screenshot of the Overview page was captured. None was faked; the README says how to take one.
