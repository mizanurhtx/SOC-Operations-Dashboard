# SOC Operations Dashboard

A local Flask and SQLite demo for reviewing a queue of 200 synthetic security alerts. It includes severity and status filters, an alert detail view, and event timelines.

![SOC dashboard overview showing alert volume, severity, and common techniques](docs/images/alert-queue.png)

## Verify a local queue

Run the walkthrough, open [the health check](http://127.0.0.1:5000/healthz) and confirm `{"status":"ok"}`. A fresh queue contains 200 alerts across 14 calendar dates through December 1, 2026. Search for a username or technique copied from a row, then compare the event count with its timeline. Search treats `%` and `_` literally.

A new demo uses a missing or zero-byte database. Existing data is preserved, including an empty queue. For another fixture, set `$env:DB_PATH = "practice.db"` in PowerShell before starting. Use a new path if an older database has different dates. Keep this synthetic lab on loopback.

For Docker, run `docker build -t soc-dashboard .` followed by `docker run --rm -p 127.0.0.1:5000:5000 soc-dashboard`.

## Walkthrough

Open the [queue preview](docs/images/alert-queue.png) or run the app and visit `http://127.0.0.1:5000`. Filter for active alerts, drill into an alert, and use its event timeline to decide what you would investigate next.

Run these commands from the repository root with a Python virtual environment active.

```bash
python -m pip install -r requirements.txt
python app.py
```

## Validation and scope

The app uses a reproducible seeded dataset. The dashboard metrics describe that fixture and the app is designed for local review.

[Testing notes](TESTING.md) · [CI runs](https://github.com/mizanurhtx/SOC-Operations-Dashboard/actions) · [Sources](SOURCES.md) · [License](LICENSE)
