---
name: aos-tune
description: Agent OS upkeep - tidy project memory and learn from worker runs what keeps failing. Use weekly, after a batch of work, when a worker keeps failing, or when the user says tune, improve the OS, consolidate or tidy memory.
---
<!-- agent-os-kit -->

# Tune the Agent OS

Two parts. Do both unless the user asked for one. **Show the user what you'd change and apply only what they approve.** Change the project's own files, never the installed kit.

## A. Tidy memory
Files: `.agent-os/STATE.md`, `decisions.md`, `lessons.md`.

1. **STATE.md:** one line per item, under ~60 lines. Move finished items out (one dated line in decisions.md). Replace "yesterday" or "next week" with dates.
2. **Contradictions:** when two notes disagree, check the code or git history to find which is true, keep that one, and note the correction.
3. **Duplicates:** merge lessons that say the same thing into one, keeping the clearest example.
4. **Stale facts:** a note naming a file, function, flag or engine gets checked to see that it still exists. Fix or remove it.
5. Never delete a decision record without asking: decisions are history.

## B. Learn from worker runs
1. **Read the evidence:** the last ~30 records in `.agent-os/runs/` (frontmatter: status, engine, model, duration; body: brief, output, DEVIATIONS) and `lessons.md`.
2. **Find patterns, not one-offs:** the same status recurring (`no-change`, `verify-failed`, `timeout`) per engine or tier; briefs that forced deviations; tasks that always needed a retry; lessons written down but not yet folded into a brief or rule.
3. **Propose at most five fixes**, each tied to the runs that show the problem: a brief template line, a routing change (start this kind of task one tier higher), a missing `--verify`, a rule in the Agent OS block, or a skill edit.

## Finish
Log what changed and why in `.agent-os/decisions.md`, and give the user a short summary.
