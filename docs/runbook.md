# Runbook
- `/health` returns 503: check PostgreSQL is running and `DATABASE_URL` is right.
- Everything is needs_info (R0): the bill layout is unknown to the reader; check `bills.raw`.
- LLM failures are logged and the offline reader is used.
- Reset (deletes all data): `docker compose down`, then `docker compose up --build`.
- Policy change: edit `policy/rules.yaml` and `policy.md`, raise `version`, restart, run tests.
