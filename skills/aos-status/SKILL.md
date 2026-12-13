---
name: aos-status
description: One compact view of Agent OS progress and spend - tasks done, what's in flight, recent worker runs, tokens per engine. Use when the user asks for status, progress or where things stand.
---
<!-- agent-os-kit -->

# Status

Gather, then report in under 15 lines of plain English:

1. **Progress:** count `- [x]` against `- [ ]` per milestone in `.agent-os/TASKS.md`, and name the next task.
2. **In flight:** the table in `.agent-os/STATE.md`.
3. **Recent runs:** the newest files in `.agent-os/runs/` (the frontmatter gives `status`, `engine`, `model`). Report how many were verified and how many failed, plus anything with `no-change` or `verify-failed`.
4. **Spend:** `aos usage` for tokens per engine. Antigravity and subscription quotas can't be read locally: say "check the app's usage page", never quote a balance.
5. **Features on:** `.agent-os/features.json`.

End with one line: what you would do next, and anything waiting on the user.
