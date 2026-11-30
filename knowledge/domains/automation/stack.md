# automation — stack

Scripts, scrapers, bots, and the APIs behind them.

## Defaults
- **Python 3.12+** for scripts/scrapers/bots; **Next.js API routes or FastAPI** for APIs a web app needs.
- Dependencies minimal: stdlib first (`json`, `csv`, `pathlib`, `httpx`, `sqlite3`). One-file scripts stay one file.
- Scheduling: Windows Task Scheduler locally, Vercel Cron for deployed jobs.

## Non-negotiables
- Fail loudly: catch exceptions only to add context, then log and exit non-zero. Never bare `except: pass`.
- Idempotent runs: re-running must not double-write, double-send or double-charge. Track processed IDs.
- Timeouts and retry-with-backoff on every network call; respect rate limits.
- Secrets from env vars or a gitignored `.env` — never hardcoded.
- Logs answer "what happened, to which record" — enough to debug at 3am.

## Layout & conventions
- Every script has a docstring header: what it does, how to run it, what it needs.
- Config at the top of the file or in one `.env` — not scattered.
- Long-running jobs write progress so they can resume, not restart.

## Worker boundaries
| May touch | May not touch |
|---|---|
| The script named in the brief, its tests | Credentials, tokens, key files |
| Parsing, transform, retry logic | Anything that sends email/SMS or spends money in a live run |
| Local fixtures | Production schedules and cron registration |
