# Changelog

## 1.0.1 — 2026-12-01

- Fixed the stored `event_count`: it was a separate random value (3–18)
  while the timeline held 3–5 events, so the detail page showed a count its
  own timeline contradicted. It is now the number of events actually
  generated, and a test asserts the displayed count matches the timeline.
  (Re-seeding changes the generated data; TESTING.md was re-measured.)
- The app now reads the `DB_PATH` environment variable, so the database can
  live on a mounted volume in Docker. The Dockerfile documents this.

## 1.0.0 — 2026-12-01

- Initial release.
- Flask dashboard with Overview, Alerts, and Alert detail pages.
- SQLite storage seeded by a deterministic synthetic generator (200 alerts,
  20 alert types, MITRE ATT&CK techniques, 14-day window).
- Server-side SVG charts: alerts by severity and alerts per day.
- Filtering by severity and status, search by title or host.
- 14 pytest tests covering pages, filtering, determinism, and seeding.
- Dockerfile and GitHub Actions CI workflow included.
