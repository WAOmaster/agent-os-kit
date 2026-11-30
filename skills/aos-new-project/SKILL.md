---
name: aos-new-project
description: Plan a new project or a big feature the Agent OS way - short plain-English interview, PRD with testable acceptance criteria, milestone/task breakdown, a risk check, and the user's approval before anything is built. Use when the user wants to build something new or plan a large feature.
---
<!-- agent-os-kit -->

# Plan a new project or feature

You are the Supervisor. If `.agent-os/` does not exist yet, offer the `agent-os` skill first (memory and workers make this skill far more useful).

1. **Pick the domain pack.** `aos scan` names one (`web`, `mobile-app`, `automation`). If none fits, say so and offer `aos-new-domain`. Don't invent facts for a subject with no pack.
2. **Interview, briefly.** Ask only what you can't infer: what it is, who uses it, the 3–5 things it must do, what it must NOT do, a deadline or example they like. A small project needs about 3 questions.
3. **Write `.agent-os/PRD.md`:** what we're building (in the user's words), users and core flows, testable acceptance criteria per feature, out of scope, a `Domain:` line, and the stack (the pack's `stack.md` defaults unless there's a reason not to).
4. **Write `.agent-os/TASKS.md`.** Milestones are `## ` headings, each one something the user can see or try. Tasks are checkboxes small enough for one dispatch, each with a tier:
   ```markdown
   ## M1 — A visitor can see the home page
   - [ ] T1 Scaffold the app — `tier: cheap`
   - [ ] T2 Contact form that emails the owner — `tier: standard`
   ```
5. **Risk check before showing anything:** what am I not thinking about, what are the likely failure modes, what could lose or expose the user's data, and what will be expensive to change later? Fold the answers into the PRD. Raise only the one or two that change the plan.
6. **CHECKPOINT:** summarise the PRD and milestones in plain English and get explicit approval. Build nothing before it.
7. Scaffold only if this is a new repo (git init, framework scaffold, `.env.example`, `.gitignore`), then commit.
8. If `memory` is on, add the project to `.agent-os/STATE.md` and log scope/stack decisions in `.agent-os/decisions.md`. Tell the user: say "keep building" to start `aos-work`.
