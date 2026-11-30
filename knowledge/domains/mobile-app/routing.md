# mobile-app — routing

Which tier to start at (`aos dispatch --tier ...`). Start cheapest, escalate after one failure.

| Task | Engine |
|---|---|
| Screens, components, styling, static content | `--tier cheap` on a file-editing engine |
| Standard feature (screen + state + storage) | `--tier standard` on a file-editing engine |
| Navigation restructures, offline sync, background tasks, native module work | `--tier hard` on a file-editing engine |
| Text-only work: summaries, copy drafts, analysis of supplied text | a text engine (free ones may keep prompts: nothing private) |
| **Permissions, ad/tracking IDs, payments, data-safety declarations, store submission** | **Supervisor — never dispatched** |

## Note
A worker cannot run the app on a device. Anything whose acceptance criterion is "it feels right on a phone" needs the Supervisor or the user to check it — write the brief so the checkable part is what the worker is judged on.
