# SOC Operations Dashboard

A local Flask and SQLite demo for reviewing a queue of 200 synthetic security alerts. It includes severity and status filters, an alert detail view, and event timelines.

![SOC dashboard overview showing alert volume, severity, and common techniques](docs/images/alert-queue.png)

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
