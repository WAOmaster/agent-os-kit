# Agent OS Kit

A supervisor/worker operating system for coding agents. It works in **Claude Code**, **OpenAI Codex** and **Google Antigravity**.

Your main agent becomes the **Supervisor**: it plans, writes short briefs, reviews diffs and gates quality. Cheaper **worker** engines (another CLI agent, a free API, a local model) do the bulk coding. Every worker run is checked by a command you trust, and recorded so the system can learn from its failures.

It **adapts to where it's installed.** It looks at your machine (which agents, tools and API keys you have) and your codebase (languages, test command, CI, existing agent instructions), then recommends features. **Nothing is switched on without your yes**, and everything it adds can be removed cleanly.

## Install

**Claude Code (plugin):**
```
/plugin marketplace add WAOmaster/agent-os-kit
/plugin install agent-os@agent-os-kit
```

**Codex, Antigravity, or all three (clone + installer):**
```
git clone https://github.com/WAOmaster/agent-os-kit
cd agent-os-kit
./install.sh          # macOS / Linux / WSL
.\install.ps1         # Windows PowerShell
```
The installer shows what it will write (the `aos` command on your PATH, plus the skills for each agent host it finds, and the prebuilt agents for Claude Code) and asks before writing anything. Requires Python 3.10+ and git. No other dependencies.

## Use

Open your agent inside any project and say **"set up agent os"**. It runs `aos onboard`, explains what it found, and asks which features you want:

| Feature | What you get |
|---|---|
| `memory` | `.agent-os/STATE.md`, `decisions.md`, `lessons.md`: work carries over between sessions |
| `rules` | A marked, removable Agent OS block in the project's `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` |
| `workers` | `aos dispatch`: send a brief to a cheaper engine; it's checked by your test command, refused if it holds a key, and recorded |
| `quality` | Quality and security checklists plus a domain pack (web, mobile app, automation) in `.agent-os/knowledge/` |
| `secret-guard` | A git pre-commit hook that blocks commits containing API keys |
| `update-check` | Git hooks that check once a day for a newer Agent OS, so your agent can suggest updating |
| `agents` | Six prebuilt Antigravity agents: developer, fixer, tester, researcher, scraper, lead. Claude Code gets its own versions without this switch (see below) |
| `command-guard` | A Claude Code hook that stops `rm -rf` on wide paths, force pushes and SQL `DROP` / `TRUNCATE` before they run |

Then say "plan a feature", "keep building", "status", "research X", "improve the OS" or "compliance check". Each is a skill.

### Global mode: every project at once
At first setup (and in the installers) you're asked: **every project on this machine, or this project only?**

| | Per project (default) | Global |
|---|---|---|
| Rules | A block in each project's `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` | One block in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`, so every project follows them |
| Memory | `<repo>/.agent-os/` | `~/.agent-os/projects/<name>-<id>/`, set up the first time the agent runs `aos where` in a codebase. Repos stay untouched |
| Secret guard, update check | Hooks in each repo | One set of shared hooks (`core.hooksPath`) for every repo. Each repo's own hooks still run first |

- **Move any time:** `aos mode global`. It previews first, then `--yes`. Projects you already set up are adopted: their notes are copied in (the originals stay) and their rules block is lifted out, so rules aren't duplicated.
- **Switch back:** `aos mode project`. It undoes exactly what global mode changed, puts each project's block back, and copies notes made while global into each project. If a file changed in both places, both versions are kept.
- **Never takes over someone else's setup.** If git already uses shared hooks from another tool (husky, company hooks), global mode leaves them alone and runs without secret-guard / update-check.
- **Check where you are:** `aos mode`.

### The `aos` command
```
aos onboard                 machine + codebase report and feature recommendations (changes nothing)
aos doctor                  which engines can work here, and how to add the rest
aos enable memory rules     preview the changes; add --yes to apply
aos disable rules --yes     remove only what Agent OS added
aos mode [global|project]   every project on this machine, or per project (preview, then --yes)
aos where                   this project's Agent OS folder (global mode sets it up on first use)
aos engines --apply         switch on the engines this machine can run
aos dispatch brief.md --tier cheap --verify "npm test"
aos update                  newer kit published? shows what changed, then --yes updates
aos guard "<command>"       would command-guard stop this command? (checks only)
aos usage                   tokens per engine
aos check                   self-tests
```

## Worker engines

All are optional. `aos doctor` tells you which ones are ready and the exact step for each one that isn't.

| Engine | Edits files | Cost | Needs |
|---|---|---|---|
| claude, codex, agy (Antigravity), qwen | yes | your subscription / quota / free | the CLI installed and signed in |
| ollama | text | free, local, private | Ollama running |
| groq, gemini, openrouter, nim | text | free tiers | an API key |
| anthropic | text | paid | an API key |

## Add-ons
`aos onboard` also lists a few tools by other people that suit an Agent OS setup, with the install line for each agent host on your machine. **Agent OS never installs them and never copies their code**: each one is a separate yes, installed from its own page under its own licence.

| Add-on | What it adds | Licence |
|---|---|---|
| [Context Mode](https://github.com/mksglu/context-mode) | Keeps long tool output (logs, test runs, large JSON) out of the agent's context, which suits `aos dispatch --verify` runs | Elastic License 2.0 |
| [Context7](https://context7.com/docs/resources/all-clients) | An MCP server with current library docs, so agents stop guessing at changed APIs | see its page |
| [Claude Code Setup](https://claude.com/marketplace/plugins/claude-code-setup) | Anthropic's read-only plugin that suggests hooks, skills, subagents and MCP servers for a codebase | see its listing |

API keys live only in `~/.agent-os/secrets.env`, which you fill in yourself. That file is never inside a repo. The kit only checks whether a key *name* is set; it never prints a value.

## Safety built in
- **Previews before changes.** Every command that writes shows the list of changes first and needs `--yes`.
- **No keys leave by accident.** A brief containing a key is refused. Workers don't inherit key or token environment variables. Run records mask keys.
- **Private material stays off free clouds.** `--private`, or a word from `~/.agent-os/private-markers.txt`, refuses free cloud engines (they may train on prompts).
- **Workers can't push.** Network `git push` is blocked for CLI workers.
- **Commands that can't be taken back wait for you** (`command-guard`). In Claude Code, a hook stops `rm -rf` on wide paths (`/`, `~`, `.`, `*`, a top-level folder, an empty `$VAR`), `git push --force` in all its forms, and SQL `DROP TABLE/DATABASE/SCHEMA` and `TRUNCATE`. The agent is told to explain and leave the command to you. Ordinary commands (`rm -rf node_modules`, `git push`) pass. Try any command with `aos guard "<command>"`.
- **A silent failure is still a failure.** A worker that exits 0 but changed nothing counts as failed, and so does one whose check fails.

### Prebuilt agents in Claude Code
The plugin, and `aos install` for git installs (in `~/.claude/agents/`), give Claude Code six subagents: `aos-developer`, `aos-fixer`, `aos-tester`, `aos-researcher`, `aos-scraper` and `aos-lead`, which delegates to the others. With the plugin their names start `agent-os:`. They use the same instructions and house rules as the Antigravity agents, with Claude Code's tool names. `aos-research` runs several researchers in parallel on a broad question and merges their notes.

The files in `claude-agents/` are generated: edit `agents/<name>/agent.md`, then run `python scripts/build_agents.py`. `aos check` fails if they drift apart.

### command-guard with a git install
The hook ships with the Claude Code plugin and does nothing until `aos enable command-guard`. If you use Claude Code from a git install without the plugin, add this to `~/.claude/settings.json` (replace `<kit>` with the output of `aos root`):
```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
  "command": "python3 \"<kit>/scripts/guard.py\" --hook"}]}]}}
```

## Updates
Your agent tells you when a new version is out, and never updates without your yes. The check uses **no AI**: a small script downloads this repo's `VERSION` file (nothing about you is sent), at most once a day, with a 2-second timeout. Three things run it:
- the Claude Code plugin, at the start of each session;
- the `update-check` git hooks, after `git pull` or a branch switch;
- any `aos` command.

To update: `aos update` for git installs, or `/plugin marketplace update agent-os-kit` in Claude Code. To turn the check off, set `AGENT_OS_NO_UPDATE_CHECK=1`.

## Layout
```
scripts/    aos.py (command), dispatch.py, envscan.py, features.py, globalmode.py, secret_scan.py, runlog.py,
            guard.py (command-guard hook), addons.py (add-ons onboard suggests), build_agents.py
skills/     agent-os, aos-work, aos-new-project, aos-status, aos-research, aos-new-domain,
            aos-new-skill, aos-improve, aos-consolidate, aos-compliance-check
knowledge/  core checklists, brief template, roles; domain packs
agents/     prebuilt Antigravity agents (the source)
claude-agents/  the same agents for Claude Code, generated from agents/
config/     engines.template.json (every engine off until `aos engines --apply`)
rules/      the Agent OS block added to instruction files
```

## Contributing
Run `python scripts/aos.py check` before a pull request. `tests/test_no_leaks.py` fails on any key, personal path or email in the repo. Maintainers also run it with `AGENT_OS_LEAK_MARKERS=<a private word list kept outside the repo>`.

MIT licence.
