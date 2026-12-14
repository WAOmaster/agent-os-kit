---
name: agent-os
description: Set up and run the Agent OS (supervisor/worker system) in the current project or globally in every project - check the machine and codebase, explain what was found, and switch on only the features the user agrees to (memory, rules, cheap worker engines, quality gate, secret guard, command guard, prebuilt agents); guide them through any missing install, sign-in or API key. Use when the user says agent os, set up agent os, onboard, enable or disable an agent os feature, aos doctor, global mode, aos mode, or asks what this machine can use for workers.
---
<!-- agent-os-kit -->

# Agent OS: onboard and manage

The Agent OS makes you the **Supervisor**: you plan, brief, review and gate quality, and cheaper **worker** engines write bulk code. It adapts to the machine and codebase it finds, and **nothing changes without the user's yes**.

## 0. Find the `aos` command
Run `aos root`. If it is not found, the kit is two folders above this SKILL.md (`<kit>/skills/agent-os/SKILL.md`): use `python "<kit>/scripts/aos.py"` in place of `aos` below, and offer `aos install` (step 4) so it is on PATH next time. Python 3.10+ is required. If Python is missing, tell the user to install it from python.org and stop.

## 1. Look (changes nothing)
Run `aos onboard` in the project root. It reports:
- **Machine:** which agent host you are in, which hosts and tools are installed, which worker engines are ready, and the exact install, sign-in or key step for each one that is not.
- **Codebase:** languages, test/build commands, CI, existing agent instruction files, any committed `.env` files, and which domain pack fits.
- **Features:** each one marked `on`, `recommended`, `available` or `unavailable (reason)`.

Also read the README and the main entry points yourself (a few files, not a sweep), so your summary is about *this* project, not just counts.

## 1b. Global or this project only? (ask once, at first setup)
`aos onboard` ends with the current mode. If it is `project` and the user has not chosen before, ask (AskUserQuestion where available):
- **Global:** Agent OS in every project on this machine, existing and new. Rules go once into the user-level instruction files (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`). Each codebase's memory lives in `~/.agent-os/projects/`, so repos stay untouched. One set of shared git hooks guards every repo, and each repo's own hooks still run. Projects already set up are adopted: their notes are copied in and their rules block is lifted out.
- **This project only:** the per-project setup in steps 2-3.

Either can be changed later, and **switching back undoes exactly what global mode changed** (`aos mode project`; notes made while global go back into each project). For global: run `aos mode global` (add `--features a,b` if the user picks features; the default is what their projects already use), show the preview, then `--yes` only after they agree. Then skip to step 4. In global mode, `aos enable` / `aos disable` change the feature set for every project.

**Working in global mode:** at the start of a session in any codebase, run `aos where`. It prints this project's Agent OS folder (set up on first use) and its verify command. Wherever any aos skill says `.agent-os/`, use that folder. Set a project's verify command with `aos enable --verify "<cmd>"`.

## 2. Explain, then ask
In plain English and briefly: what the project is, what the machine can already do, and what each recommended feature would add. Warn about real risks you saw (an `.env` file tracked in git, no tests, no CI). Then ask the user which features to switch on (AskUserQuestion with multiSelect where available), with the recommended ones listed first:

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

## 3. Apply what they chose
1. Run `aos enable <features>` **without** `--yes` and show the user the list of changes it prints.
2. Only after they agree, run it again with `--yes`. If the detected test command is wrong, pass `--verify "<cmd>"`.
3. `workers` needs at least one engine: run `aos engines --apply`, show the preview, then `--yes`. For each missing engine the user wants, give its setup line from `aos doctor` (install command, sign-in, or where to get the key). **Keys go only in `~/.agent-os/secrets.env`, typed by the user. Never ask them to paste a key into the chat, and never write one yourself.** Re-run `aos engines --apply` after they add one. `doctor` only sees that a CLI is installed, not that it is signed in: before relying on an engine, run `aos engines --test <name>` (one tiny call) and fix any sign-in it reveals.
4. Offer `aos install` (preview, then `--yes`): puts `aos` on PATH and copies the skills to every installed agent host (Claude Code, Codex, Antigravity).

**Updates:** when a session-start message, a git hook or `aos` says an update is available, tell the user in one line and offer it. `aos update` shows what changed; run it with `--yes` only after they agree. Plugin installs update with `/plugin marketplace update agent-os-kit`.

To turn something off: `aos disable <feature>` (preview, then `--yes`). It removes only what Agent OS added, and the user's notes in `.agent-os/` are kept.

## 4. Improve the project (also with consent)
After onboarding, offer up to three concrete improvements from what you saw: a missing test command, a missing `.env.example`, a CI file, a tracked secret to rotate. Each one is a separate yes.

`aos onboard` ends with **add-ons**: other people's tools that suit Agent OS (Context Mode, Context7, Claude Code Setup). Mention the ones that fit what you saw, in a line each, with their licence. Install one only after the user's yes, with the exact line onboard printed, from the add-on's own source. Never copy an add-on's code into the project or the kit.

## Rules
- Never switch on a feature, edit an instruction file, or install anything without an explicit yes in this conversation.
- Never read or print the contents of `secrets.env` or any `.env`; only check whether a key name is set (`aos doctor` does this).
- If `memory` is on, write a dated line to `.agent-os/decisions.md` saying which features were chosen and why.
- End by telling the user what is now on, what they can say next ("plan a feature" → `aos-new-project`, "keep building" → `aos-work`, "status" → `aos-status`), and anything still waiting on them.
