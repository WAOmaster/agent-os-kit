# Changelog

Bump `VERSION` and `.claude-plugin/plugin.json` together; installed kits compare against `VERSION` on `main`.

## Unreleased
- **command-guard** (new feature, off until `aos enable command-guard`): a Claude Code PreToolUse hook that stops `rm -rf` on wide paths, force pushes and SQL `DROP` / `TRUNCATE`, and tells the agent to leave them to the user. Works in project and global mode. `aos guard "<command>"` shows what it would do.
- **Add-ons in `aos onboard`:** Context Mode, Context7 and Claude Code Setup, with install lines for the hosts on the machine. Agent OS links to them and never installs or copies them.
- **Prebuilt agents for Claude Code:** `aos-developer`, `aos-fixer`, `aos-tester`, `aos-researcher`, `aos-scraper` and `aos-lead`, generated from the Antigravity agents with Claude Code tool names (`scripts/build_agents.py`, checked by `aos check`). The plugin lists them in `plugin.json`, which also stops Claude Code loading the Antigravity files, whose tool names it can't use. `aos install` copies them to `~/.claude/agents/` for git installs.
- **Fewer, sharper skills:** `aos-consolidate` and `aos-improve` are now one skill, `aos-tune` (tidy memory, learn from worker runs). `aos install` and `aos update` remove our old copies of the two; a skill of the same name that isn't ours is kept. The `agent-os` skill keeps its steps and moves the feature table, global mode, engine setup and updates into `reference.md`, opened only when needed (1,228 words to about 600). Skill descriptions, which load in every session, went from about 560 words to about 350, keeping the phrases that trigger them. `tests/test_skills.py` holds those limits.
- **`aos-research` in parallel:** in Claude Code it splits a broad question across several `aos-researcher` subagents at once, then checks and merges their notes.

## 0.2.0
- **Global mode:** `aos mode global` puts Agent OS in every project on the machine (user-level rules, memory in `~/.agent-os/projects/`, shared git hooks that still run each repo's own). Projects already set up are adopted. `aos mode project` switches back, undoing exactly what global mode changed. Installers and the `agent-os` skill ask which mode you want.
- `aos where`: this project's Agent OS folder. `aos enable --verify "<cmd>"` sets a project's check on its own.

## 0.1.0
- First release: `aos onboard / doctor / scan / enable / disable / engines / dispatch / install / update`.
- Features: memory, rules, workers, quality, secret-guard, update-check, agents.
- No-AI update check: git hooks, a Claude Code session hook and `aos` commands look for a newer `VERSION` once a day.
