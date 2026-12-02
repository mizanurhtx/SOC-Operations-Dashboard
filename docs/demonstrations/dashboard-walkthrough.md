# SOC Operations Dashboard — Walkthrough and Demonstration

> **Execution status — live-verified 2026-12-01.**
> The walkthrough steps below were verified against the running app
> (started locally, `python app.py`; overview KPIs 200 total / 124
> open, severity filter, alert #1 detail with timeline, 404 for
> `/alerts/99999` — all confirmed by HTTP checks on 2026-12-01) and
> the test suite was re-run the same day: **14 passed in 0.83s**
> (`.venv/bin/python -m pytest SOC-Operations-Dashboard -q`,
> Python 3.12). Values below are either from that live run or quoted
> from `TESTING.md` / the README (recorded 2026-12-01) or traced from
> the deterministic generator (seed 42) and the templates.

All data is synthetic. Hostnames are invented, external IPs are from
the RFC 5737 documentation ranges, usernames are invented. Nothing
real is stored.

## 1. Start the application

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python app.py
```

(`requirements.txt` alone is enough to run the app; `requirements-dev.txt`
adds pytest for the tests. Windows PowerShell equivalents are in the
README, §8.)

On first run the app creates `alerts.db` next to `app.py` and seeds it.
The generator prints:

```text
Seeded alerts.db with 200 alerts (seed=42).
```

Then open <http://127.0.0.1:5000>. The dev server binds `127.0.0.1`
and runs with `debug=False` (`app.py`, bottom of file). Do not expose
it to the internet as-is: there is no authentication (see §8).

## 2. Walkthrough — step by step

### Step 1 — Overview (`/`)

What you see (values recorded in `TESTING.md`, seed 42):

| KPI | Value |
|---|---|
| Total alerts | 200 |
| Open / investigating | 124 |
| Alerts in last 24h | 14 |
| Median time to close | 43.5 hours |

Below the KPIs: "Open alerts by severity" (server-side SVG bar chart
plus table) — Critical 30, High 47, Medium 42, Low 5; "Top MITRE
ATT&CK techniques" — T1021.001 (18), T1021.002 (16), T1110.001 (15),
T1048 (14), T1204.002 (14); and "Alerts per day" (SVG bar chart,
14 days, 2026-11-17 to 2026-12-01).

Note: timestamps are anchored to 2026-12-01 12:00 UTC by the generator,
so "last 24h" is measured against that anchor, not the current time
(README §14).

### Step 2 — Alert queue (`/alerts`)

A table of all 200 alerts: ID, title, severity, status, host, user,
technique, first seen. The filter form (a GET form) offers:

- Severity: All / Critical / High / Medium / Low
- Status: All / Open / Investigating / Contained / Closed
- Search (title or host), e.g. `WS-` or `phishing`

### Step 3 — Filter by severity

Select **Severity: Critical** and submit (or open
`/alerts?severity=Critical`). Only Critical rows are listed.
Recorded check (`TESTING.md`, curl table): HTTP 200, only Critical
rows. The test suite covers this
(`test_filter_by_severity_critical`).

### Step 4 — Filter by status

Select **Status: Closed** (or open `/alerts?status=Closed`).
46 rows — the seeded data has 46 Closed alerts (`TESTING.md`).
Recorded check: HTTP 200, only Closed rows
(`test_filter_by_status_closed`).

### Step 5 — Search by host

Search `WS-` (or open `/alerts?q=WS-`). Matching rows are returned;
a search with no match (`q=zzz-no-such-host-zzz`) shows
"No alerts match those filters."
(`test_search_by_host`, `test_search_no_results_shows_message`.)

### Step 6 — Open one alert

Click any alert title. Worked example — **Alert #1**
(values from `docs/images/alert-detail.png`, verified against the
generator templates in `tools/generate_alerts.py`):

| Field | Value |
|---|---|
| Title | Phishing email link clicked by user |
| Severity | High |
| Status | Closed |
| Host | WS-0859 |
| User | d.garcia |
| Source IP | 203.0.113.42 (RFC 5737 documentation range) |
| MITRE ATT&CK | T1566.002 — Initial Access |
| First seen | 2026-11-20T08:17:00 |
| Last seen | 2026-11-20T11:31:00 |
| Related events | 4 |
| Time to close | 6.7 hours |

**What happened:** "A user clicked a link in a message that failed SPF
and DMARC. The destination domain was registered 2 days ago."

**Recommended next step:** "Reset the user's credentials, check for a
session-token theft, and block the domain at the web proxy."

**Timeline** (4 entries, evenly spaced between first and last seen;
step text from the generator, in order):

1. `2026-11-20T08:17:00` — Alert raised by SIEM.
2. Analyst assigned: triage started.
3. Host WS-0859 checked against asset inventory.
4. Related events pulled from the SIEM for the last 24 hours.

The "Related events" count shown on the page always equals the number
of timeline entries — the test suite asserts this
(`test_alert_detail_returns_200_with_timeline`).

### Step 7 — Missing alert

Open `/alerts/99999`. The app returns **404**, as designed
(`test_alert_detail_404_for_missing_id`).

### Step 8 — Investigation outcome: NOT IMPLEMENTED

There is **no way to record an investigation outcome in the app**.
Evidence:

- `app.py` defines exactly three routes, all GET: `/`, `/alerts`,
  `/alerts/<int:alert_id>`. There is no POST route.
- The templates contain no status-change form — the only form is the
  GET filter form on `/alerts`.
- The README (§15, "Future Development Roadmap") lists "Assign to me
  and status-change actions (POST with CSRF protection)" as future
  work.

Do not present the dashboard as a writable queue. In a demo, record
the outcome outside the app (for example in the incident report or
ticket) and say so. The alert detail page gives the analyst the
facts and a recommended next step; acting on them happens elsewhere.

## 3. Two-minute demo script

| Time | Do | Say |
|---|---|---|
| 0:00 | Open `http://127.0.0.1:5000` | "200 synthetic alerts, 14 days, seeded deterministically — the same seed always produces the same queue." |
| 0:20 | Point at the KPIs and severity chart | "124 open or investigating; Critical 30, High 47. Median close 43.5 hours." |
| 0:40 | `/alerts`, filter Severity: Critical | "Filtering is a GET query — severity, status, and free-text search on title or host." |
| 1:00 | Open Alert #1 | "Full fields, MITRE technique, what happened, a recommended next step, and a 4-event timeline." |
| 1:30 | Point at the timeline and the recommendation | "The count matches the timeline — a test asserts that, because an earlier build showed a count the timeline contradicted." |
| 1:50 | Open `/alerts/99999` | "Missing IDs 404. And one honest limit: the queue is read-only — there is no status-change or outcome recording yet." |

## 4. Test evidence

Recorded in `TESTING.md` (2026-12-01; Linux, Python 3.12.3,
Flask 3.1.3, pytest 9.2.0) — **not re-run in this session**
(see the banner at the top of this document):

```text
14 passed in 0.94s
```

The 14 tests (counted in `tests/test_dashboard.py`): overview KPIs
and both charts, alerts table, severity filter, status filter, host
search, no-results message, alert detail with timeline, 404 for a
missing ID, generator determinism, generator counts/severities, seed
creates 200 alerts with linked events and zero orphans, and the fixed
date anchor.

Live-server curl checks recorded in `TESTING.md`: `/` 200,
`/alerts` 200, `/alerts?severity=Critical` 200,
`/alerts?status=Closed` 200, `/alerts?q=WS-` 200, `/alerts/1` 200,
`/alerts/99999` 404, `/static/style.css` 200.

## 5. Screenshots — verification

Viewed against the current templates and the recorded values in this
session:

- `docs/images/alert-queue.png` — matches `templates/overview.html`
  and the recorded KPIs (200 / 124 / 14 / 43.5h; severity 30 / 47 /
  42 / 5; top techniques as listed in §2). **Not stale.**
- `docs/images/alert-detail.png` — matches
  `templates/alert_detail.html` and the Alert #1 values in §2.
  **Not stale.** Note the image is cropped below the first timeline
  entry — the rest of the timeline continues below the fold.
- `docs/images/tests.png` — pytest output, 14 passed (see §4).

## 6. Known limitations (for the demo)

- **Read-only.** No status change, assignment, or outcome recording
  (§2, Step 8).
- **Synthetic data only.** No live ingestion from a SIEM, EDR, or
  ticketing system; alerts change only when the generator is re-run.
- **Single user, no authentication, no audit log.** Local demo only.
- **Flask dev server.** For real use, run behind Gunicorn/uWSGI and a
  reverse proxy with auth.
- **Fixed date anchor (2026-12-01).** "Last 24h" is relative to the
  anchor, not today.
- **Docker image not built.** The Dockerfile exists but was never
  built in this environment (Docker not installed); see `TESTING.md`.
- **No pagination.** The alerts table renders all 200 rows at once.
