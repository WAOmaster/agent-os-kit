<!-- agent-os-kit -->
# Agent OS: reference for the agent-os skill

Open this when SKILL.md points here. Everything in it still needs the user's yes before anything changes.

## Features
| Feature | What the user gets |
|---|---|
| `memory` | `.agent-os/STATE.md`, `decisions.md`, `lessons.md`, so work carries over between sessions |
| `rules` | A marked, removable Agent OS block in this project's `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` |
| `workers` | `aos dispatch`: tasks go to cheaper engines, are checked by a command, and every run is recorded |
| `quality` | Quality and security checklists plus the matching domain pack, copied into `.agent-os/knowledge/` |
| `secret-guard` | A pre-commit hook that blocks commits containing API keys |
| `update-check` | Git hooks that check once a day (no AI) for a newer Agent OS, so you can suggest it |
| `agents` | Six prebuilt Antigravity agents (developer, fixer, tester, researcher, scraper, lead). Claude Code already has its own versions (aos-developer and so on) from the plugin or `aos install`, so this switch is only for Antigravity |
| `command-guard` | In Claude Code, a hook stops `rm -rf` on wide paths, force pushes and SQL DROP / TRUNCATE before they run |

## Global mode or this project only
- **Global:** Agent OS in every project on this machine, existing and new. Rules go once into the user-level instruction files (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`). Each codebase's memory lives in `~/.agent-os/projects/`, so repos stay untouched. One set of shared git hooks guards every repo, and each repo's own hooks still run. Projects already set up are adopted: their notes are copied in and their rules block is lifted out.
- **This project only:** the per-project setup in SKILL.md steps 2-3.

Either can be changed later, and **switching back undoes exactly what global mode changed** (`aos mode project`; notes made while global go back into each project). For global: run `aos mode global` (add `--features a,b` if the user picks features; the default is what their projects already use), show the preview, then `--yes` only after they agree. In global mode, `aos enable` / `aos disable` change the feature set for every project.

**Working in global mode:** at the start of a session in any codebase, run `aos where`. It prints this project's Agent OS folder (set up on first use) and its verify command. Wherever any aos skill says `.agent-os/`, use that folder. Set a project's verify command with `aos enable --verify "<cmd>"`.

## Worker engines and keys
`workers` needs at least one engine: run `aos engines --apply`, show the preview, then `--yes`. For each missing engine the user wants, give its setup line from `aos doctor` (install command, sign-in, or where to get the key). **Keys go only in `~/.agent-os/secrets.env`, typed by the user. Never ask them to paste a key into the chat, and never write one yourself.** Re-run `aos engines --apply` after they add one. `doctor` only sees that a CLI is installed, not that it is signed in: before relying on an engine, run `aos engines --test <name>` (one tiny call) and fix any sign-in it reveals.

## Updates and turning things off
When a session-start message, a git hook or `aos` says an update is available, tell the user in one line and offer it. `aos update` shows what changed; run it with `--yes` only after they agree. Plugin installs update with `/plugin marketplace update agent-os-kit`.

`aos disable <feature>` (preview, then `--yes`) removes only what Agent OS added; the user's notes in `.agent-os/` are kept.
