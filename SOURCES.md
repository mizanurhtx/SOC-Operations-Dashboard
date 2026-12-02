# Sources

Verification date: **2026-12-01**. Every technical claim in this project traces to one of the sources below.

| Source | Publisher | URL | Section | What it supports |
|---|---|---|---|---|
| Flask 3.1 documentation — Quickstart | Pallets | https://flask.palletsprojects.com/en/3.1.x/quickstart/ | Quickstart, routing, `render_template` | App structure, route decorators, template rendering |
| Flask 3.1 documentation — Application factories | Pallets | https://flask.palletsprojects.com/en/3.1.x/patterns/appfactories/ | Application factories | The `create_app` factory used so tests can pass a temporary database |
| Flask 3.1 documentation — Testing | Pallets | https://flask.palletsprojects.com/en/3.1.x/testing/ | Testing Flask applications | `app.test_client()` usage in the test suite |
| Jinja2 3.1 documentation — Templates | Pallets | https://jinja.palletsprojects.com/en/3.1.x/templates/ | Template designer documentation | Template inheritance, filters, `url_for` in templates |
| Python 3.12 documentation — `sqlite3` | Python Software Foundation | https://docs.python.org/3/library/sqlite3.html | sqlite3 module | SQLite access, `row_factory`, parameterized queries |
| Python 3.12 documentation — `random` | Python Software Foundation | https://docs.python.org/3/library/random.html | random module | Seeded `random.Random(seed)` for deterministic generation |
| Python 3.12 documentation — `statistics` | Python Software Foundation | https://docs.python.org/3/library/statistics.html | statistics module | Median time to close (`statistics.median`) |
| pytest documentation | pytest development team | https://docs.pytest.org/en/stable/ | Usage and fixtures | Test framework, `tmp_path` fixture |
| MITRE ATT&CK Enterprise | MITRE | https://attack.mitre.org/ | Techniques T1110.001, T1078, T1204.002, T1566.002, T1048, T1059.001, T1053.005, T1021.001, T1021.002, T1003.001, T1071.004, T1071.001, T1091, T1528, T1074.001, T1562.001, T1486 | Technique IDs and tactic names used by the alert templates |
| NIST SP 800-61 Rev. 3 — Incident Handling Guide | NIST | https://csrc.nist.gov/pubs/sp/800/61/r3/final | Incident handling phases | Status values (Open / Investigating / Contained / Closed) and the triage framing of the detail page |
| RFC 5737 — IPv4 Address Blocks Reserved for Documentation | IETF | https://www.rfc-editor.org/rfc/rfc5737 | Section 3 | Synthetic external IPs in generated data (`203.0.113.0/24`, `198.51.100.0/24`) |
| RFC 1918 — Address Allocation for Private Internets | IETF | https://www.rfc-editor.org/rfc/rfc1918 | Section 3 | Private address ranges used for internal hosts (`10.0.0.0/8`, `172.16.0.0/12`) |
| Docker documentation — Dockerfile reference | Docker | https://docs.docker.com/reference/dockerfile/ | Dockerfile reference | `FROM python:3.12-slim`, `WORKDIR`, `COPY`, `EXPOSE`, `CMD` in the Dockerfile |
| OWASP ASVS 4.0 | OWASP | https://owasp.org/www-project-application-security-verification-standard/ | V5 (validation) | Parameterized queries and input validation in the alerts filter |
