# Manim Studio — Repository Architecture & 10-Phase Integration Blueprint

> Strictly **no-AI** Text-to-Manim video creation platform integrated directly into the existing Better-T-Stack monorepo (`d:\React_manim\manim-app`).

---

## 1. Existing Stack (Preserved)

| Layer | Technology & Version | Location |
| --- | --- | --- |
| Monorepo / Build | pnpm `11.15.1`, Vite Plus `1.10.0`, TypeScript `^6.0.3` | `package.json`, `pnpm-workspace.yaml`, `bts.jsonc` |
| Frontend | TanStack Start `^1.170.1`, TanStack Router `^1.171.0`, React `^19.3.1`, Tailwind CSS v4, `@manim-app/ui` | `apps/web/` |
| API | tRPC v11 (`@trpc/server`, `@trpc/client`, `@trpc/tanstack-react-query`) | `packages/api/`, `apps/web/src/routes/api/trpc/$.ts` |
| Auth | Better Auth `1.7.30` + Drizzle adapter (`relations-v2`) + `tanstackStartCookies` | `packages/auth/`, `apps/web/src/routes/api/auth/$.ts` |
| Database / ORM | Drizzle ORM `1.0.0-rc.6` + Cloudflare D1 (prod) + `@libsql/client` SQLite (local dev) | `packages/db/`, `apps/web/src/lib/local-db.ts` |
| Env / Infra | Varlock `1.26.0`, Alchemy (`@alchemy.run/cloudflare`) | `apps/web/.env.schema`, `packages/infra/alchemy.run.ts` |
| Shared TS Engine | `@manim-app/scene-engine` (Zod v4 SceneIR, client preview & shared types) | `packages/scene-engine/` |
| Python Renderer | Python `3.12.13` (`uv`), Manim CE `0.22.1`, FastAPI `0.168.5`, uvicorn `0.58.0`, Pydantic `2.14.4`, FFmpeg `9.0`, MiKTeX | `services/renderer/` |

---

## 2. Current Commands

Run from `d:\React_manim\manim-app`:

- `pnpm run dev` / `pnpm dev:all` — Starts FastAPI (`:8000`, `--reload-dir app`) and Vite dev (`:3001`, local SQLite) together via `start-dev.ps1`.
- `pnpm dev:web` — Starts Vite dev server only (`:3001`).
- `pnpm dev:cf` — Starts Alchemy Cloudflare Worker + D1 dev runtime.
- `pnpm dev:renderer` — Starts FastAPI Uvicorn server only (`:8000`).
- `pnpm db:generate` — Generates Drizzle SQLite/D1 migrations in `packages/db/src/migrations`.
- `pnpm check-types` — Runs `tsc --noEmit` across all workspace packages and builds `apps/web`.
- `pnpm deploy` / `pnpm destroy` — Deploys or tears down via Alchemy Cloudflare stack.

---

## 3. Existing Database Configuration

- **Production (D1)**: Bound as `DB` in `packages/infra/alchemy.run.ts`, pointing to migrations under `packages/db/src/migrations`.
- **Local Dev (SQLite)**: When `ENV.DB` is absent (under `vp dev`), `apps/web/src/services.ts` uses `apps/web/src/lib/local-db.ts` (`file:../../local-dev.db` via `@libsql/client`) and auto-initializes tables idempotently.
- **Current tables**: `user`, `session`, `account`, `verification`, `animation_job`, `video_asset`.
- **Phase 3 additive migration**: `projects`, `generation_jobs`, `scenes`, `videos` (keeping `animation_job` / `video_asset` temporarily until all routes migrate cleanly).

---

## 4. Target Python Modular Structure (`services/renderer/`)

Evolving `services/renderer/` in-place (preserving the working Python 3.12 venv, Manim `0.22.1`, FFmpeg encoder, and existing tests):

```text
services/renderer/
├── app/
│   ├── main.py              # FastAPI entrypoint (existing working routes + Phase 2 /api/*)
│   ├── api/                 # Phase 2: /api/generate, /api/jobs/*, /api/scenes/*, /api/videos/*
│   ├── core/                # Phase 2: config, API-key security, structured logging
│   ├── schemas/             # Phase 2–4: Pydantic SceneIR v2 & API request/response models
│   └── workers/             # Phase 2: 10-stage background job manager & cancel/cleanup
├── engine/
│   ├── analyzer/            # Phase 4: tokenizer, sentence, entity, quantity, action, relationship, concept (spaCy + rules)
│   ├── planner/             # Phase 4: concept-driven multi-scene planner -> SceneIR v2
│   ├── grammar/             # Phase 6: 18 reusable animation grammar operations
│   ├── objects/             # Phase 5: procedural Manim VGroup builders + SVG loader
│   ├── actions/             # Phase 6: native Manim action implementations
│   ├── generator/           # Phase 7: trusted IR -> per-scene Manim generator
│   └── renderer/            # Phase 7: isolated per-scene MP4 segment renderer + FFmpeg stitcher
├── assets/                  # Optional curated static SVGs (icons/accents)
├── generated/               # Cached per-scene & stitched MP4 output segments (dev storage)
├── tests/                   # Automated pytest suites
├── pyproject.toml           # uv project definition (Python 3.12)
└── requirements.txt         # pip-compatible dependency mirror
```

---

## 5. Environment Variables (Server-Only)

| Variable | Purpose | Default (Dev) |
| --- | --- | --- |
| `MANIM_SERVICE_URL` | Primary URL of the FastAPI Manim rendering service | `http://127.0.0.1:8000` |
| `MANIM_SERVICE_API_KEY` | Optional shared secret sent in `X-Renderer-Api-Key` (required in prod) | `""` |
| `RENDERER_URL` | Legacy fallback alias for `MANIM_SERVICE_URL` during transition | `http://127.0.0.1:8000` |
| `RENDERER_API_KEY` | Legacy fallback alias for `MANIM_SERVICE_API_KEY` during transition | `""` |

Secrets are never exposed to client bundles.

---

## 6. Files Modified vs Created Across Phases 1–10

### Phase 1 (Completed)
- **Created**: `ARCHITECTURE.md`, `services/renderer/requirements.txt`, modular package `__init__.py` files under `services/renderer/app/{api,core,schemas,workers}` and `services/renderer/engine/{analyzer,planner,grammar,objects,actions,generator,renderer}`, `assets/.gitkeep`, `generated/.gitkeep`.
- **Modified**: `apps/web/.env.schema`, `apps/web/src/lib/cloudflare-workers-mock.ts`, `apps/web/src/context.ts`, `packages/infra/alchemy.run.ts` (added `MANIM_SERVICE_URL` / `MANIM_SERVICE_API_KEY` with fallback to `RENDERER_URL` / `RENDERER_API_KEY`).

### Upcoming Phases (2–10)
- **Phase 2**: `app/api/routes.py`, `app/core/{config,security,logging}.py`, `app/schemas/`, `app/workers/job_manager.py`, `/api/generate` circle MP4 smoke test.
- **Phase 3**: `packages/db/src/schema/projects.ts` (+ Drizzle migration), `packages/api/src/routers/{projects,generation,scenes,assets}.ts`, update `local-db.ts`.
- **Phase 4**: Install `spacy` + `en_core_web_sm`; build `engine/analyzer/*`, `engine/planner/*`, SceneIR v2 schemas.
- **Phase 5**: Build `engine/objects/*` (fruits, ball, box, car w/ rotating wheels, bicycle, bus, articulated human, stickman, house, table, chair, shapes, numbers, math symbols, water cycle elements) + optional `assets/*.svg`.
- **Phase 6**: Build `engine/grammar/*` and `engine/actions/*` (all 18 operations).
- **Phase 7**: Build `engine/generator/*` and `engine/renderer/*` (per-scene cached MP4 segments + FFmpeg concat/transitions + single-scene regeneration).
- **Phase 8**: Upgrade Create Video UI with style/resolution/FPS/quality controls, real 10-stage progress, logs drawer, cancel/retry, inline MP4 player & download.
- **Phase 9**: Full Manim Studio pages (`/dashboard`, `/create` & `/studio`, `/projects/$id/scenes`, `/videos/$id`, `/assets`, `/settings`).
- **Phase 10**: Render, `ffprobe`-verify, and visually inspect all 8 mandatory conceptual test cases + regression tests.

---

## 7. Startup Guide (Two-Terminal or One-Command)

### Option A — One Command (Local Dev)
```powershell
cd d:\React_manim\manim-app
pnpm run dev
```

### Option B — Two Separate Terminals
**Terminal 1 (Web App):**
```powershell
cd d:\React_manim\manim-app
pnpm dev:web
```
**Terminal 2 (Python Manim Service):**
```powershell
cd d:\React_manim\manim-app\services\renderer
.\.venv\Scripts\uvicorn.exe app.main:app --reload --reload-dir app --port 8000
```
