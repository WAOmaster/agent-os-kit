# web — compliance

What binds a public web app. **Supervisor sign-off only.** Anything marked `needs research` is not a settled rule — settle it before release, do not assume it.

| Area | Rule | Status |
|---|---|---|
| Accessibility | WCAG 2.1 AA is the working bar: contrast, keyboard path, labels, focus order, alt text | Adopted as our standard |
| Accessibility | Whether AA is a **legal** requirement depends on jurisdiction and sector | `needs research` per market |
| Cookies / trackers | Non-essential cookies and trackers need prior consent in the EEA and UK; a "reject all" must be as easy as "accept all" | `needs research` for the exact CMP obligations we take on |
| Personal data | GDPR/UK GDPR: lawful basis, privacy notice, deletion and export on request, breach notification | `needs research` before collecting any personal data |
| US privacy | CCPA/CPRA applies above thresholds; opt-out of sale/share | `needs research` |
| Payments | Card data never touches our server — hosted checkout (Stripe et al.) only | Adopted, non-negotiable |
| Email | Marketing email needs consent and a working unsubscribe | Adopted |
| Third-party SDKs | We are responsible for what any SDK we embed does with user data | Adopted — audit before adding one |

## Gate
No release while a `needs research` row is both relevant to the build and unsettled. See `core/quality-checklist.md` → Compliance gate.
