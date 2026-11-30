---
name: aos-new-skill
description: Turn a task the user keeps repeating into a reusable skill, written from how they actually do it. Use when the user wants to automate a recurring task, create a skill, or says they keep doing something by hand.
---
<!-- agent-os-kit -->

# New skill

1. **Watch, don't guess.** Ask the user to walk through the last time they did it, or find it in recent history/notes. Capture the real steps, the inputs, where the output goes, and where they stop to decide.
2. **One job per skill.** If the description needs "and", it's probably two skills.
3. **Write `SKILL.md`** with frontmatter `name` (lowercase-hyphens) and a `description` saying what it does **and** when to use it, using the words the user actually says. Then the body: the steps, the checkpoints where it must stop and ask, which engine tier any dispatched part should use, and a short Gotchas list.
4. **Put it where the host finds it:** the project's `.claude/skills/<name>/` for one project, or the user-level skills folder (`~/.claude/skills`, `~/.codex/skills`, `~/.gemini/antigravity/skills`) for every project. Ask which.
5. **Test it once** on a real case with the user watching. Fix what went wrong, then log it in `.agent-os/decisions.md`.
