---
name: aos-research
description: Answer a factual question with a dated note where every claim has a source that was read, or says not found; in Claude Code, parallel aos-researcher subagents for broad questions. Use when a decision needs facts or the user asks to research something.
---
<!-- agent-os-kit -->

# Research note

1. **Frame it:** one question, and why it matters (which decision it unblocks). Split broad questions.
2. **Pick who searches:**
   - **Claude Code, broad question:** split it into 2-4 sub-questions that don't depend on each other and start one `aos-researcher` subagent per sub-question in the same turn, so they run in parallel (with the plugin the name is `agent-os:aos-researcher`). Give each one its sub-question, the criteria in step 3, and its own file: `.agent-os/research/<YYYY-MM-DD>-<slug>-<n>.md`. A narrow question needs one researcher, not several.
   - **Elsewhere:** your own web search/fetch tools if you have them; otherwise dispatch to an engine with web access (Antigravity can browse; text-only engines can't and must never be asked for facts): `aos dispatch <brief> --engine agy --tier cheap --expect .agent-os/research/<slug>.md`.
3. **The brief's acceptance criteria are about sourcing, not prose:** every claim has a URL that was opened and read; quote the exact line for numbers, dates, prices and limits; say "not found" rather than guess; note the date each source was published or checked.
4. **Check it.** Open two or three of the cited URLs yourself and confirm the claims (from each researcher's note when several ran). A note with unchecked sources isn't done.
5. **Save it** to `.agent-os/research/<YYYY-MM-DD>-<slug>.md` (several researchers: merge their notes into this one, keep every claim with its source, give both sides where they disagree, then delete the part files): question, short answer, the facts with sources, open questions. Tell the user the answer in two or three sentences, with what's still uncertain.
