# Changelog

Bump `VERSION` and `.claude-plugin/plugin.json` together; installed kits compare against `VERSION` on `main`.

## Unreleased
- **command-guard** (new feature, off until `aos enable command-guard`): a Claude Code PreToolUse hook that stops `rm -rf` on wide paths, force pushes and SQL `DROP` / `TRUNCATE`, and tells the agent to leave them to the user. Works in project and global mode. `aos guard "<command>"` shows what it would do.
- **Add-ons in `aos onboard`:** Context Mode, Context7 and Claude Code Setup, with install lines for the hosts on the machine. Agent OS links to them and never installs or copies them.

## 0.2.0
- **Global mode:** `aos mode global` puts Agent OS in every project on the machine (user-level rules, memory in `~/.agent-os/projects/`, shared git hooks that still run each repo's own). Projects already set up are adopted. `aos mode project` switches back, undoing exactly what global mode changed. Installers and the `agent-os` skill ask which mode you want.
- `aos where`: this project's Agent OS folder. `aos enable --verify "<cmd>"` sets a project's check on its own.

## 0.1.0
- First release: `aos onboard / doctor / scan / enable / disable / engines / dispatch / install / update`.
- Features: memory, rules, workers, quality, secret-guard, update-check, agents.
- No-AI update check: git hooks, a Claude Code session hook and `aos` commands look for a newer `VERSION` once a day.
