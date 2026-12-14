---
name: agent-os
description: Set up and manage Agent OS here or in every project - check the machine and codebase, switch on only the features the user agrees to, and guide any missing install or key. Use for agent os, set up, onboard, enable or disable a feature, global mode, aos doctor.
---
<!-- agent-os-kit -->

# Agent OS: onboard and manage

The Agent OS makes you the **Supervisor**: you plan, brief, review and gate quality, and cheaper **worker** engines write bulk code. **Nothing changes without the user's yes.** Details for steps 1b-3 are in `reference.md` beside this file: open it when you reach them.

## 0. Find the `aos` command
Run `aos root`. If it is not found, the kit is two folders above this file (`<kit>/skills/agent-os/SKILL.md`): use `python "<kit>/scripts/aos.py"` in place of `aos`, and offer `aos install` (step 3) so it is on PATH next time. Python 3.10+ is required; if it is missing, tell the user to install it from python.org and stop.

## 1. Look (changes nothing)
Run `aos onboard` in the project root. It reports the machine (hosts, tools, which worker engines are ready and the exact step for each that isn't), the codebase (languages, test/build commands, CI, agent instruction files, committed `.env` files, matching domain pack), each feature's status, the mode, and add-ons. Also read the README and main entry points yourself (a few files, not a sweep), so your summary is about *this* project.

## 1b. Global or this project only? (ask once, at first setup)
If the mode is `project` and the user hasn't chosen before, ask which they want. The trade-offs and commands are under "Global mode" in `reference.md`. For global, run `aos mode global`, show the preview, `--yes` after they agree, then skip to step 3.

## 2. Explain, then ask
Briefly and plainly: what the project is, what the machine can already do, and what each recommended feature would add (the table in `reference.md`). Warn about real risks you saw (an `.env` tracked in git, no tests, no CI). Ask which features to switch on (AskUserQuestion with multiSelect where available), recommended ones first.

## 3. Apply what they chose
1. Run `aos enable <features>` **without** `--yes` and show the changes it prints. Only after they agree, run it with `--yes` (add `--verify "<cmd>"` if the detected test command is wrong).
2. `workers` needs an engine: follow "Worker engines and keys" in `reference.md`. Keys are typed by the user into `~/.agent-os/secrets.env`, never pasted into the chat.
3. Offer `aos install` (preview, then `--yes`): `aos` on PATH, the skills for every installed host, and the prebuilt agents for Claude Code.

Updates and `aos disable`: see `reference.md`.

## 4. Improve the project (also with consent)
Offer up to three concrete improvements from what you saw (a missing test command, `.env.example`, CI file, a tracked secret to rotate), each a separate yes. Mention the add-ons onboard listed that fit, a line each with their licence; install one only after a yes, with the line onboard printed, from its own source. Never copy an add-on's code into the project or the kit.

## Rules
- Never switch on a feature, edit an instruction file, or install anything without an explicit yes in this conversation.
- Never read or print `secrets.env` or any `.env`; only check whether a key name is set (`aos doctor` does this).
- If `memory` is on, write a dated line to `.agent-os/decisions.md` saying which features were chosen and why.
- End by telling the user what is now on, what they can say next ("plan a feature", "keep building", "status"), and anything still waiting on them.
