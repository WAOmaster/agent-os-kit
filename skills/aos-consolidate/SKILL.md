---
name: aos-consolidate
description: Tidy the Agent OS project memory - turn relative dates into absolute ones, resolve contradictions, merge duplicates, archive finished items, and keep STATE.md to one page. Use weekly, when memory feels stale or self-contradictory, or when the user says consolidate or tidy memory.
---
<!-- agent-os-kit -->

# Consolidate memory

Files: `.agent-os/STATE.md`, `decisions.md`, `lessons.md`.

1. **STATE.md:** one line per item, under ~60 lines. Move finished items out (one dated line in decisions.md). Replace "yesterday" or "next week" with dates.
2. **Contradictions:** when two notes disagree, check the code or git history to find which is true, keep that one, and note the correction.
3. **Duplicates:** merge lessons that say the same thing into one, keeping the clearest example.
4. **Stale facts:** a note naming a file, function, flag or engine gets checked to see that it still exists. Fix or remove it.
5. Show the user a short summary of what changed. Don't delete a decision record without asking: decisions are history.
