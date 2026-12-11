# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 1.0.x | Yes |

## Reporting a vulnerability

If you find a security vulnerability, **do not open a public GitHub issue containing exploit details, credentials, or sensitive information**. If GitHub's private vulnerability reporting is enabled for this repository, use its **Security → Report a vulnerability** flow. Otherwise, contact the repository owner privately via an established channel and ask for a secure way to share details. Do not test systems you do not own or lack explicit authorization to assess.

## Scope and design notes

- This is a **local demo web app**, not a production system. It has no authentication, no roles, and no audit log. Anyone who can reach the server sees every alert. Do not expose it to the internet as-is; put it behind a reverse proxy with auth if you deploy it.
- All database queries use parameterized SQL. Filter and search input from the query string is bound as parameters, never interpolated into SQL, and Jinja2 auto-escapes everything rendered in templates.
- The Flask dev server is used (`debug=False`, binds `127.0.0.1` by default). For real use, run it behind Gunicorn or uWSGI.
- The app depends on Flask and its normal dependencies (Werkzeug, Jinja2, click, blinker, itsdangerous, MarkupSafe), all pinned in `requirements.txt`. There are no other third-party dependencies.
- All data is synthetic: hostnames are invented, external IPs are RFC 5737 documentation addresses, usernames are invented. Nothing real is stored, and the generated database (`alerts.db`) is gitignored, never committed.
- No credentials, tokens, or API keys are stored in this repository.
- Secrets scanning and Dependabot alerts are enabled on the GitHub repository.

## Authentication documentation

The current request flow, credential and token handling status, and safe local Docker example are documented in [docs/authentication.md](docs/authentication.md). No application authentication or authorization is currently implemented.
