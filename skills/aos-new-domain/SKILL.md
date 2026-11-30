---
name: aos-new-domain
description: Teach the Agent OS a new kind of work by researching it and writing a four-file domain pack (stack, quality, compliance, routing). Use when a project needs a subject the OS has no pack for - games, fintech, data science, embedded, browser extensions, etc.
---
<!-- agent-os-kit -->

# New domain pack

Existing packs: `web`, `mobile-app`, `automation` (see `aos root` → `knowledge/domains/`). New packs go in the project at `.agent-os/knowledge/<name>/`.

1. **Scope** with the user in one or two questions: which platform, which stack, and whether there's a release target (store, regulator, client).
2. **List the questions** each file needs answered, then run `aos-research` for anything not already certain. Packs are built from sourced facts, never from memory.
3. **Write the four files**, each short and concrete:
   - `stack.md`: default tools and versions, project layout, which files workers may and may not touch, known traps.
   - `quality.md`: review items this kind of work adds on top of the core checklist.
   - `compliance.md`: rules that bind a release (store policy, privacy law, licences), each with a source. Mark anything unverified `needs research`.
   - `routing.md`: which tasks start at `--tier cheap`, `standard` or `hard`, and which are **Supervisor only, never dispatched**.
4. **Show the user** a three-line summary, and record the new pack in `.agent-os/decisions.md`.
