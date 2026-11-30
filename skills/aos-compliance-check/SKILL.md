---
name: aos-compliance-check
description: The gate before a release - check the project against its domain pack's compliance.md rule by rule and write a dated verdict per rule. Supervisor only, never dispatched. Use before shipping or a store submission, and immediately for any change touching consent, personal data, payments, ad identifiers or credentials.
---
<!-- agent-os-kit -->

# Compliance check

**You do this yourself. Never dispatch it to a worker.**

1. Read the domain pack's `compliance.md` in full (`.agent-os/knowledge/<domain>/`, or the kit's `knowledge/domains/<domain>/`) and the core `security.md`.
2. For **every** rule, check the actual code, config and listing, and write one line: `satisfied` (with the evidence: file, line, or the command you ran), `not applicable` (why), or `open` (what's missing, and who owns it).
3. A rule marked `needs research` that applies to this release must be researched (`aos-research`) before you can pass it. An unverified rule isn't a passed rule.
4. Check every third-party SDK or service the project added for what its presence obliges you to do (privacy disclosures, data-safety forms, licence notices).
5. Save the report to `.agent-os/compliance/<YYYY-MM-DD>.md`. **Any `open` item blocks release.** Tell the user in plain English what blocks and what to do, and never mark it passed on their behalf.
