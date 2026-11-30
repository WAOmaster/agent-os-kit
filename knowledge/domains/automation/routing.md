# automation — routing

Which tier to start at (`aos dispatch --tier ...`). Start cheapest, escalate after one failure.

| Task | Engine |
|---|---|
| One-file scripts, parsers, CSV/JSON transforms, glue | `--tier cheap` on a file-editing engine |
| Standard job (fetch → transform → store, with retries) | `--tier standard` on a file-editing engine |
| Concurrency, resumable state, tricky parsing, refactors | `--tier hard` on a file-editing engine |
| Text-only work: summaries, copy drafts, analysis of supplied text | a text engine (free ones may keep prompts: nothing private) |
| **Credentials, live sends, anything spending money, cron registration** | **Supervisor — never dispatched** |

## Note
A worker will happily run the script against the live system to "verify" it. Say in the brief which fixture or dry-run flag to use, or expect a real send.
