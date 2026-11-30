# mobile-app — stack

For phone apps. Games are a different pack (`game-android`) — different engine, different store rules.

## Defaults
- **React Native via Expo + TypeScript.** Expo Router for navigation. EAS for builds and store submission.
- State: React hooks + context; add Zustand only when context gets painful.
- Storage: `expo-sqlite` or AsyncStorage for small data; sync to a backend only if the product needs it.

## Non-negotiables
- Test on small (iPhone SE) and large screens; safe-area insets handled (`SafeAreaView`).
- Touch targets ≥ 44px; loading/disabled states on every button that triggers async work.
- Offline: the app must not crash without network; show a friendly message.
- Inputs never hidden behind the keyboard (`KeyboardAvoidingView`).
- Permissions requested in context with an explanation, not at launch.

## Layout & conventions
- Screens in `app/` (Expo Router file-based); shared UI in `components/`; logic in `lib/`.
- No native modules unless Expo lacks the capability — staying in the managed workflow keeps builds simple.

## Worker boundaries
| May touch | May not touch |
|---|---|
| Screens, components, hooks, styles, tests | Permission declarations and their justification strings |
| `lib/` helpers | Store metadata, privacy/data-safety declarations |
| Local storage code | Anything reading a key or handling payment |
