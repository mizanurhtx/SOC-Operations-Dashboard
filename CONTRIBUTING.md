# Contributing

Contributions are welcome. Please keep them small, defensive, and tested.

## Ground rules

1. **Defensive only.** No offensive tooling, no exploit code, no credential theft, no network scanning.
2. **Synthetic data only.** Never commit real logs, real IP addresses from production, or real credentials.
3. **Keep dependencies minimal.** The app runs on Flask plus its normal dependencies (see `requirements.txt`). Do not add a new dependency without a clear, documented reason.
4. **Tests required.** Every new feature or bug fix needs a pytest test. Run `python -m pytest -v` before opening a pull request — all tests must pass.
5. **Document what you change.** Update the README, `TESTING.md`, and `CHANGELOG.md` when behaviour changes.

## Workflow

1. Fork the repository and create a branch: `git checkout -b feat/short-description`.
2. Make the change with tests.
3. Run the full check suite (see TESTING.md).
4. Commit with a conventional message, e.g. `feat: add CSV export to the alerts page`, `fix: handle empty search results`, `docs: clarify Windows setup`.
5. Open a pull request against `main` with a short description of what changed and why.

## Commit message format

- `feat:` new tool or feature
- `fix:` bug fix
- `test:` test-only change
- `docs:` documentation change
- `security:` security-relevant fix
- `chore:` maintenance
