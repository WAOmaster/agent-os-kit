# Changelog

Bump `VERSION` and `.claude-plugin/plugin.json` together; installed kits compare against `VERSION` on `main`.

## 0.1.0
- First release: `aos onboard / doctor / scan / enable / disable / engines / dispatch / install / update`.
- Features: memory, rules, workers, quality, secret-guard, update-check, agents.
- No-AI update check: git hooks, a Claude Code session hook and `aos` commands look for a newer `VERSION` once a day.
