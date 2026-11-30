# Changelog

Bump `VERSION` and `.claude-plugin/plugin.json` together; installed kits compare against `VERSION` on `main`.

## 0.2.0
- **Global mode:** `aos mode global` puts Agent OS in every project on the machine (user-level rules, memory in `~/.agent-os/projects/`, shared git hooks that still run each repo's own). Projects already set up are adopted. `aos mode project` switches back, undoing exactly what global mode changed. Installers and the `agent-os` skill ask which mode you want.
- `aos where`: this project's Agent OS folder. `aos enable --verify "<cmd>"` sets a project's check on its own.

## 0.1.0
- First release: `aos onboard / doctor / scan / enable / disable / engines / dispatch / install / update`.
- Features: memory, rules, workers, quality, secret-guard, update-check, agents.
- No-AI update check: git hooks, a Claude Code session hook and `aos` commands look for a newer `VERSION` once a day.
