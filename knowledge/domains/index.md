# Domain packs

Four files per kind of work: `stack.md` (defaults and known traps), `quality.md` (extra review items), `compliance.md` (rules that bind releases), `routing.md` (which tier to start at). `aos scan` picks one from the codebase; the `quality` feature copies it into `.agent-os/knowledge/`.

| Pack | For |
|---|---|
| `web/` | Websites and web apps (React, Next.js, Vue, Svelte, Vite, Express, static sites) |
| `mobile-app/` | iOS / Android apps (React Native, Expo, Flutter, native) |
| `automation/` | Scripts, scrapers, data jobs, bots, scheduled tasks |

Need another subject? The `aos-new-domain` skill researches it and writes a new four-file pack.
