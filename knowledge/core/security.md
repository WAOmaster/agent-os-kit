# Security pack

Applies to every project. The Supervisor reviews security-sensitive diffs personally; never delegated unchecked.

## Secrets
- All secrets in environment variables; `.env` in `.gitignore` from the first commit; `.env.example` lists required keys without values.
- Rotate any secret that ever touched a commit. Assume it leaked.

## Trust boundaries
- Validate all external input: forms, URL/query params, uploads, webhook payloads, API responses. Allowlist over blocklist.
- Parameterised queries always. String-built SQL fails review.
- Encode output into HTML; never bypass the framework with `innerHTML` / `dangerouslySetInnerHTML` unless sanitised.

## Auth and sessions
- Never hand-roll auth, password hashing or crypto. Use the platform's libraries.
- Authorisation is checked server-side on every request. Hiding a button is not access control.

## Web
- HTTPS only; secure, httpOnly cookies; CSRF protection on state-changing posts.
- Uploads: restrict type and size; store outside the web root.

## Operational
- Prefer well-known dependencies; run `npm audit` / `pip-audit` before release.
- Error pages never leak stack traces or internals.
- Rate-limit public endpoints that send email/SMS or call paid APIs.
