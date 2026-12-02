# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 1.0.x | Yes |

## Reporting a vulnerability

If you find a security issue in this repository, please report it by opening a GitHub issue with the label `security`, or by contacting the repository owner through GitHub. Do not include exploit code for a live system, and do not test the app against systems you do not own or have explicit permission to test.

## Scope and design notes

- This is a **local demo web app**, not a production system. It has no authentication, no roles, and no audit log. Anyone who can reach the server sees every alert. Do not expose it to the internet as-is; put it behind a reverse proxy with auth if you deploy it.
- All database queries use parameterized SQL. Filter and search input from the query string is bound as parameters, never interpolated into SQL, and Jinja2 auto-escapes everything rendered in templates.
- The Flask dev server is used (`debug=False`, binds `127.0.0.1` by default). For real use, run it behind Gunicorn or uWSGI.
- The app depends on Flask and its normal dependencies (Werkzeug, Jinja2, click, blinker, itsdangerous, MarkupSafe), all pinned in `requirements.txt`. There are no other third-party dependencies.
- All data is synthetic: hostnames are invented, external IPs are RFC 5737 documentation addresses, usernames are invented. Nothing real is stored, and the generated database (`alerts.db`) is gitignored, never committed.
- No credentials, tokens, or API keys are stored in this repository.
- Secrets scanning and Dependabot alerts are enabled on the GitHub repository.
