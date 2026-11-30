# Roles: who does what

An agent here is not a separate program. It is **role × domain pack × engine tier**. The role says what to produce, the domain pack says which facts to use, the tier says how much model to spend.

| Role | Produces | Default |
|---|---|---|
| Analyst | `PRD.md`: plain English, testable acceptance criteria | Supervisor |
| Researcher | Dated, sourced note; every claim with a URL, or "not found" | Worker with web access |
| Designer | The design artefact (wireframes, schema, game design doc) | Supervisor drafts, worker expands |
| Architect | Structure, data model, the seams a worker may touch | Supervisor |
| Developer | Code from briefs | Worker, cheap tier, escalate on failure |
| QA | Test plan, tests, verification runs | Worker + Supervisor verification |
| Compliance | Sign-off against the domain's `compliance.md` | **Supervisor only** |
| Release | Build, rollout, what to do if it breaks | Supervisor + user confirmation |

## Rules that outrank the table
1. **Compliance and security never dispatch.**
2. **A fact must come from an engine that can reach a source.** Text-only engines may only reshape material handed to them.
3. **Escalate on failure, not in advance.** Start at the cheapest capable tier; move up after one failure.
4. One role can be several tasks. One task is never several roles: split it.
