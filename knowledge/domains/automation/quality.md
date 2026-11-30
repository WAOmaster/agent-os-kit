# automation — quality

Additions to `knowledge/core/quality-checklist.md`. Both lists must pass.

- [ ] Fails loudly, not silently — errors logged with enough context to identify the record.
- [ ] Idempotent where re-running is possible: no double-send, double-charge, double-write.
- [ ] Rate limits and timeouts on every external call; retries back off.
- [ ] A dry-run or `--limit` path exists for anything that writes, sends or spends.
- [ ] Partial failure leaves a recoverable state — the job can resume, not just restart.
- [ ] The script runs from a clean checkout with only documented env vars set.
- [ ] Malformed input produces a named error, not a stack trace or a silent skip.
