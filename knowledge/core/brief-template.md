# Worker brief template

Workers get **briefs, never transcripts**. A worker cannot read your conversation, so anything it needs must be in the brief. A few hundred tokens is the target. Save briefs in `.agent-os/briefs/`.

Dispatch: `aos dispatch .agent-os/briefs/<task>.md --tier cheap|standard|hard --verify "<command>"`

**`--verify` is the acceptance criteria as a command** (the test run, the build, a small script). The worker's own claim is not evidence; exit 0 from your command is.

```
GOAL
<one sentence: what exists at the end that does not exist now>

FILES YOU MAY TOUCH
<explicit list. "Create X" or "Modify Y". Everything else is off limits.>

CONTEXT
<the minimum a stranger needs: what this project is, what the surrounding code does,
the relevant conventions pasted in, not linked>

DECISIONS ALREADY MADE: DO NOT REDESIGN
<locked choices. Every one you leave out is one the worker will re-argue at your cost.>

ACCEPTANCE CRITERIA
1. <numbered, checkable by reading the output or running one command>
2. <"builds clean" and "tests pass" are criteria, not assumptions>

EVIDENCE (at the end of your reply)
- The exact commands you ran to prove each criterion, and their real output (last lines).
- DEVIATIONS: every place you did something the brief did not say, and why. "None" if none.

CONSTRAINTS
Commit locally. Do not push. Do not deploy.
If the repo or environment is not in the state this brief assumes, STOP and report it.
Do not fix it, do not initialise it, do not work around it.

Be concise. No filler, no preamble, fewer words.
```

## Why the footers are not optional
- **"Do not push. Do not deploy."** Workers have pushed unprompted, and a repo that auto-deploys branches will put half-finished code (and any key in it) on a public preview.
- **"Be concise..."** cuts worker output tokens and, by stopping it overthinking, raises accuracy. It constrains the worker, never how you explain things to the user.
- **"STOP and report"** stops a worker quietly "repairing" a wrong assumption in the brief, which turns a brief mistake into an invisible change on disk.
- **EVIDENCE + DEVIATIONS** turn a claim into proof, and put silent plan changes in the run record where the aos-tune skill can find them.

## Before you dispatch
- Trace the real code path first. Writing the brief is the cheapest place to discover the task is scoped wrong.
- Read `.agent-os/lessons.md` for this kind of task and fold its warnings in.
- Security, compliance, payments and credentials are never dispatched.
