# Quality checklist: the review gate

Every task passes this list (and the domain pack's `quality.md`, when one is in use) before it counts as done. Review the **diff**, not whole files.

## Always
- [ ] Does what the acceptance criteria say, verified by running it, not by reading it.
- [ ] Build passes; existing tests still pass; new non-trivial logic has at least one test.
- [ ] **Mutation-checked:** delete each new guard clause, and gut each function that performs an effect. Something must go red each time. Green tests that survive their own code being removed prove nothing.
- [ ] **One real call** to every external API, model id or endpoint the change touches. Mocks cannot catch a wrong URL, model name or auth header.
- [ ] No secrets, API keys or passwords in code: environment variables only, `.env` in `.gitignore`.
- [ ] **No secret in anything the browser downloads.** `VITE_*`, `NEXT_PUBLIC_*`, `REACT_APP_*` values are baked into public JavaScript. Paid-API calls go through a server function that holds the key.
- [ ] Input validated at trust boundaries (users, files, network).
- [ ] Errors handled where data could be lost or the app could crash; messages are human-readable.
- [ ] No dead code, no commented-out blocks, no TODO without a task.
- [ ] Naming and style match the surrounding code.

## Visual gate (anything a human looks at)
- [ ] A worker's self-report is not visual verification. Someone has seen a screenshot, a preview or the running thing.
- [ ] "Works" and "looks right" are checked separately; they fail independently.
- [ ] Criteria that are feelings ("polished", "reads clearly") are turned into something checkable, or given to a human.

## Compliance gate (Supervisor only, never dispatched)
Runs before release, and immediately for anything touching consent, personal data, payments, ad identifiers or a store listing.
- [ ] The domain pack's `compliance.md` has been read; every rule this project touches is satisfied or listed as open with an owner.
- [ ] No third-party SDK added without checking what its presence obliges you to do.

## Before release
- [ ] Full test suite and production build pass clean.
- [ ] A stranger could use it without instructions (or instructions exist).
- [ ] The user has seen a preview and approved.
