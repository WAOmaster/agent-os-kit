# web — quality

Additions to `knowledge/core/quality-checklist.md`. Both lists must pass.

- [ ] Works on mobile viewport (375px) and desktop.
- [ ] Images have alt text; interactive elements are keyboard-reachable; every form field has a label.
- [ ] Visible focus state on everything focusable.
- [ ] No console errors in the browser.
- [ ] Page title + meta description set.
- [ ] Every data fetch has a loading state and an error state the user can understand.
- [ ] No stale-response race: a fetch that can be superseded is either aborted or version-checked.
- [ ] Any list query has an explicit ceiling, and the UI says so when it is hit. *(Analytics silently capped at 1000 rows.)*
- [ ] Destructive actions state what else they delete before they do it.
