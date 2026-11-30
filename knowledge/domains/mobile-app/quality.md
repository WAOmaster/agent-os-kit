# mobile-app — quality

Additions to `knowledge/core/quality-checklist.md`. Both lists must pass.

- [ ] Works on small (iPhone SE) and large screens; safe areas respected on notched devices.
- [ ] Handles offline and slow network without crashing; the message says what to do next.
- [ ] Touch targets ≥ 44px.
- [ ] Android hardware back button does the expected thing on every screen.
- [ ] No unbounded list render — long lists are virtualised.
- [ ] Every async button has a pressed/disabled state; double-tap cannot double-submit.
- [ ] App survives being backgrounded and resumed mid-task without losing input.
- [ ] Permissions requested in context, with a reason the user can read.
