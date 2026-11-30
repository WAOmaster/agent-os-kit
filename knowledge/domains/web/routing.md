# web — routing

Which tier to start at (`aos dispatch --tier ...`). Start cheapest, escalate after one failure.

| Task | Engine |
|---|---|
| Pages, components, styling, copy, boilerplate CRUD | `--tier cheap` on a file-editing engine |
| Standard feature slice (UI + route + data) | `--tier standard` on a file-editing engine |
| State machines, caching, race conditions, refactors across files | `--tier hard` on a file-editing engine |
| Text-only work: summaries, copy drafts, analysis of supplied text | a text engine (free ones may keep prompts: nothing private) |
| **Auth, route matchers, service-role keys, RLS, payments, consent** | **Supervisor — never dispatched** |

## Proven here
- A standard-tier model handled a full feature slice first try; hard-tier models handled the hard slices first try.
- Two workers pushed to remote unprompted. The brief footer in `core/brief-template.md` is the fix — it is not optional.
