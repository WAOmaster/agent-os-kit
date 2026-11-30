---
name: aos-work
description: Run the Agent OS supervisor/worker loop - pick the next task, write a brief, dispatch it to a cheap worker engine with an automatic check, review the diff, commit or retry, until a milestone or a budget stop. Use when the user says work, continue, keep building, or names a task to progress.
---
<!-- agent-os-kit -->

# The supervisor/worker loop

Needs the `workers` feature (`aos engines` shows at least one engine on). If it's off, offer the `agent-os` skill, or do the task yourself.

Read `.agent-os/STATE.md` and `.agent-os/lessons.md` first. Tasks come from `.agent-os/TASKS.md`, or from the user.

## Repeat until a milestone is done, a budget warning appears, or there are no tasks
1. **Pick** the next `- [ ]` task. Leave it unticked until it passes review.
2. **Brief.** Use `.agent-os/knowledge/brief-template.md` (or the kit's `knowledge/core/brief-template.md`) and save it in `.agent-os/briefs/<task>.md`. Paste in the conventions the worker needs, because it can't read your context. Fold in matching warnings from lessons. **Don't dispatch** security, credentials, payments, consent or compliance work: do it yourself.
3. **Dispatch.** Note `git rev-parse HEAD` first.
   `aos dispatch .agent-os/briefs/<task>.md --tier <tier from TASKS.md> --verify "<command that proves the criteria>"`
   Add `--private` for client, employer or personal material. Exit codes: 0 done/verified · 2 refused (key or private material in the brief) · 3 **changed nothing (a failure, often a quota limit)** · 4 check failed · 124 timed out.
4. **Review:** `git log <before>..HEAD` and `git diff <before>`, because some workers commit their own work. Judge it against the quality checklist and the domain pack's `quality.md`. Re-run the worker's proof commands yourself, and read its EVIDENCE and DEVIATIONS. For non-trivial changes, have a different engine try to break it (dispatch the diff with "find one input where this fails; write it as a failing test or say none found").
5. **Verdict.** On a pass, tick the task and commit with a clear message. On a fail, discard what's unusable and retry **once** with a brief that names the failures, at the next tier up. A second failure means you fix it yourself or ask the user, and you append what happened to `.agent-os/lessons.md`.
6. **Checkpoints:** milestone complete → stop and show the user what they can now try. Budget or quota warning → stop and say so. Anything irreversible (deploy, publish, purchase, delete) → stop and ask.

## On stopping
Update `.agent-os/STATE.md`. Tell the user in plain English what got built, which engines did the work, and what's next.

## Gotchas
- Exit 0 is not success. Check the diff or the `--expect` file: a quota death can exit 0 having written nothing.
- Never pass a key in a brief. Workers read keys from the project's `.env`.
- Workers that can't see a screen can't judge looks. Visual criteria go to the user.
