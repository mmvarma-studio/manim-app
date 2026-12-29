# Universal Animation Ecosystem — Architecture v2 (Strictly No-AI)

## Policy
- **Zero AI / Zero LLM / Zero ML**: enforced automatically by `scripts/verify-no-ai.mjs` (runs inside `pnpm check`).
- No `openai`, `anthropic`, `transformers`, `torch`, `onnxruntime`, `spacy`, neural TTS, or cloud AI APIs.

## Monorepo Layout
- `packages/knowledge-library/` — versioned offline JSON packs (English & Telugu dictionaries, synonyms, 70+ objects, 12 environments, scientific constants/units/reactions, concepts, templates, actions).
- `packages/scene-engine/` — canonical **Scene DSL v2.0** Zod schema (`scene-dsl-v2.schema.json`), lossless v1.0 → v2.0 migration, default `1920x1080@30fps` MP4/H.264 export profile.
- `packages/db/` — Drizzle ORM schema preserving existing auth/job/site-access tables + additive ecosystem tables (`project`, `project_version`, `scene_record`, `character_preset`, `media_asset`, `batch_job`, `render_queue_job`, `plugin_record`, `performance_sample`, `workspace_layout`, `user_preference`).
- `packages/api/` — tRPC v11 routers (`projects`, `planner`, `characters`, `media`, `audio`, `batch`, `plugins`, `telemetry`, `settings`) plus preserved `jobs` and `siteAccess`.
- `apps/web/` — TanStack Start + React 19 UI (EN + తెలుగు), `/studio`, `/workspace`, `/projects`, `/library`, `/batch`, `/performance`, `/plugins`, `/learning`, `/settings`, and `/api/worker/*` durable lease-queue endpoints.
- `services/renderer/` — Python 3.12 deterministic engine: pure rule-based EN/TE NLP, visual object selector, SymPy/AST validator, fixed-timestep physics, Manim CE + SVG + optional HTML/CSS/JS renderer, FFmpeg compositor (audio/SFX/BGM/subtitles/thumbnails), offline SAPI5/`espeak-ng` TTS, AST Python security guard, telemetry & error classifier.
- `services/cloud-worker/` — portable non-Docker Linux systemd polling daemon claiming jobs atomically from `render_queue_job` and uploading results to R2.
- `apps/desktop/` — lightweight Tauri v2 desktop wrapper + Windows NSIS `.exe` installer optimized for Windows 11 8 GB RAM machines.
