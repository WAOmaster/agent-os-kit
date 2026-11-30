# mobile-app — compliance

App-store and privacy obligations. **Supervisor sign-off only.** `needs research` means unsettled — settle it before release rather than assuming.

| Area | Rule | Status |
|---|---|---|
| Store review | Both stores reject on privacy-declaration mismatches more often than on code | Adopted — declarations are a release blocker, not paperwork |
| Data safety / privacy nutrition | The declared data collection must match what the app and **every SDK in it** actually collects | Adopted |
| Third-party SDKs | We are responsible for the compliance of any SDK we embed | Adopted |
| Target API level | Both stores enforce a minimum target SDK with dated deadlines | `needs research` — dates move yearly |
| Consent (EEA/UK) | Tracking and non-essential data need prior consent; a certified CMP may be required | `needs research` |
| Ad / tracking identifiers | Use and declaration of advertising IDs is separately regulated | `needs research` |
| Children | If the audience could include children, a stricter regime applies (COPPA and store-specific families policy) | `needs research` if in scope |
| Payments | In-app purchase of digital goods generally must use the store's billing | `needs research` per store and product type |
| Accessibility | Platform accessibility basics: labels for screen readers, dynamic type, contrast | Adopted as our standard |

## Gate
No release while a `needs research` row is both relevant and unsettled. See `core/quality-checklist.md` → Compliance gate.
