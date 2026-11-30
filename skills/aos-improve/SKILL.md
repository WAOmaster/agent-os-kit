---
name: aos-improve
description: Make the Agent OS better from its own history - read recent worker run records and lessons, find what keeps failing (briefs, engines, tiers, missing checks), and propose concrete fixes to briefs, rules, routing or skills. Use after a batch of work, when a worker keeps failing the same way, or when the user asks to improve or tune the OS.
---
<!-- agent-os-kit -->

# Improve from run history

1. **Read the evidence:** the last ~30 records in `.agent-os/runs/` (frontmatter: status, engine, model, duration; body: brief, output, DEVIATIONS) and `.agent-os/lessons.md`.
2. **Find patterns, not one-offs:** the same status recurring (`no-change`, `verify-failed`, `timeout`) per engine or tier; briefs that forced deviations; tasks that always needed a retry; lessons written down but not yet folded into a brief or rule.
3. **Propose at most five fixes**, each tied to the runs that show the problem: a brief template line, a routing change (start this kind of task one tier higher), a missing `--verify`, a rule in the Agent OS block, or a skill edit.
4. **CHECKPOINT:** show the fixes and apply only the ones the user approves. Change the project's own files, never the installed kit.
5. Log what changed and why in `.agent-os/decisions.md`.
