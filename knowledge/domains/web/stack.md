# web — stack

## Defaults
- **Next.js (App Router) + TypeScript + Tailwind CSS.** Deploy target: Vercel.
- Server Components by default; `"use client"` only when interactivity requires it.
- Forms: native `<form>` + Server Actions before reaching for libraries.
- Data: the simplest store that fits (SQLite/Postgres via a Vercel marketplace provider). No ORM ceremony for tiny apps.
- Auth: never hand-rolled — Clerk or Auth.js.

## Non-negotiables
- Responsive from 375px up; test both ends.
- Semantic HTML first (`button`, `nav`, `main`, `label`) — accessibility falls out of it.
- `next/image` for images; fonts via `next/font`.
- Loading and error states for every data fetch (`loading.tsx`, `error.tsx`).
- Env vars for all config/secrets; never `NEXT_PUBLIC_` a secret.
- **Loading `.env.local` is the framework's job, not Node's.** A standalone script (`tsx scripts/foo.ts`, a seed, an eval harness) gets `undefined` for every var the Next app sees fine. Run it with Node's own `--env-file=.env.local` — stdlib, no `dotenv` dependency: `npx tsx --env-file=.env.local path/to/script.ts`. Symptom is a confident "API key is not configured" from code that demonstrably works inside the app.
- **Next.js reads `.env.local` from the app folder only** — the one holding `package.json`. A `.env.local` in a repo root *above* the app is invisible, and the failure is silent: `process.env.X` is `undefined`, so the route throws a generic 5xx and looks like a broken integration, not a missing file. When a project keeps the app in a subfolder (`repo/app-name/`), each consumer gets its own env file. Commit a `.env.example` listing the required names (add `!.env.example` to `.gitignore`, since `.env*` blocks it).
- No layout shift from unsized media; no blocking third-party scripts in `<head>`.
- **Tailwind silently drops an opacity modifier on an arbitrary CSS-variable colour.** `border-[var(--gold)]/40`, `bg-[var(--paper-raise)]/90` and friends compile to *nothing* — not a fallback, not a warning, no build error. The border or background simply never paints, and on a pale ground that reads as "flat design" rather than as a bug; one project had 161 of them and no card in the app had ever drawn a border. Write `border-[color-mix(in_srgb,var(--gold)_40%,transparent)]` instead (underscores are Tailwind's spaces). Grep for `-\[var\(--[a-z-]*\)\]/[0-9]` before trusting any variable-driven palette.
- **Re-skin a section by redefining the tokens on its root, not by editing each component.** A wizard that needs a different palette from the rest of the app gets `.wizard-root { --accent: ...; --card: ... }`; the alternative is the same change in five step files and one of them always gets missed.

## Layout & conventions
- File-based routing mirrors the sitemap; colocate components with the route that uses them; share only what is actually shared (`components/`, `lib/`).
- One component per file; props typed; no `any`.
- Tailwind utilities inline; extract a component (not a CSS file) when repetition hurts.

## Worker boundaries
| May touch | May not touch |
|---|---|
| Route files, components, styles, tests | `middleware.ts` / route matchers (auth surface) |
| `lib/` helpers | Anything reading a service-role or admin key |
| Migrations the brief names | Schema decisions not in the brief |
