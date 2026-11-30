# automation — compliance

Scripts touch other people's systems and data, which is where the obligations come from. **Supervisor sign-off only.**

| Area | Rule | Status |
|---|---|---|
| Scraping | A site's Terms of Service and `robots.txt` bind what we may collect and how fast | Adopted — check both before writing a scraper |
| Scraping | Whether ToS breach is legally actionable varies by jurisdiction | `needs research` if the target matters |
| Rate | Never generate load a human user could not — throttle, identify the agent, cache | Adopted |
| Personal data | Scraped or processed personal data falls under GDPR/UK GDPR like any other | `needs research` before collecting any |
| Data retention | Keep only what the job needs, only as long as it needs it | Adopted |
| Email/SMS | Automated sending needs consent, an unsubscribe path, and rate limits | Adopted |
| Credentials | Only credentials the user has explicitly provided for that system. Never reuse across systems | Adopted, non-negotiable |
| Financial | No script executes a trade, transfer or purchase without a human confirming that specific action | Adopted, non-negotiable |

## Gate
No production schedule while a `needs research` row is both relevant and unsettled.
