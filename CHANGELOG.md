# Changelog

## 1.0.0 — 2026-12-01

- Initial release.
- Flask dashboard with Overview, Alerts, and Alert detail pages.
- SQLite storage seeded by a deterministic synthetic generator (200 alerts,
  20 alert types, MITRE ATT&CK techniques, 14-day window).
- Server-side SVG charts: alerts by severity and alerts per day.
- Filtering by severity and status, search by title or host.
- 14 pytest tests covering pages, filtering, determinism, and seeding.
- Dockerfile and GitHub Actions CI workflow included.
