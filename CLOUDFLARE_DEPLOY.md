# Cloudflare-Only Production Architecture & Deployment Guide

100% Cloudflare-hosted, 24/7 Text-to-Manim video generation platform. **No laptop, no local Docker, and no external rendering servers required.**

## Architecture

```text
User Browser (any device)
  → Cloudflare Worker (apps/web — React / TanStack Start / Better Auth / tRPC)
    → Cloudflare D1 (animation_job + video_asset)
    → Cloudflare Queue (render-queue + render-dlq)
      → Cloudflare Worker (apps/renderer-worker)
        → Durable Object (ManimRendererDO)
          → Cloudflare Container (standard-2: 1 vCPU, 6 GiB RAM, 12 GB disk, enableInternet: false)
            → FastAPI + Manim CE + FFmpeg (ephemeral disk, cleaned after upload)
        → Cloudflare R2 (VIDEOS_BUCKET — MP4 storage, served with HTTP Range requests)
  → Video Player (/api/videos/:id streaming straight from R2)
```

## Components Added

| File | Purpose |
| --- | --- |
| [services/renderer/Dockerfile](services/renderer/Dockerfile) | Python 3.12 + Cairo + Pango + FFmpeg + fonts + FastAPI container (`INSTALL_LATEX=false` by default; flip to `true` for full TeXLive). |
| [services/renderer/.dockerignore](services/renderer/.dockerignore) | Keeps build context slim and excludes `.venv`, `generated/`, `work/`, `storage/`. |
| [.github/workflows/build-renderer-image.yml](.github/workflows/build-renderer-image.yml) | Remote CI builds `linux/amd64` OCI image (no local Docker), runs a Manim/FFmpeg smoke test, pushes to `registry.cloudflare.com/<account-id>/manim-renderer`, and prints the immutable `@sha256:...` digest. |
| [apps/renderer-worker/src/index.ts](apps/renderer-worker/src/index.ts) | Queue consumer + DLQ handler + `ManimRendererDO` Durable Object managing Container lifecycle, D1 progress updates, user cancellation, timeouts, retries, R2 MP4 upload, and ephemeral artifact cleanup. |
| [packages/infra/alchemy.run.ts](packages/infra/alchemy.run.ts) | Provisions `render-queue`, `render-dlq`, `RENDER_QUEUE` binding on `web`, and (when `MANIM_CONTAINER_IMAGE` is set) `ManimRenderer` container + `renderer-worker` + Queue consumers + observability/traces. |
| [services/renderer/engine/subjects/recognition.py](services/renderer/engine/subjects/recognition.py) & [multi_subject_scenes.py](services/renderer/engine/generator/multi_subject_scenes.py) | Added deterministic `phys_gravity` scene (falling apple, Earth, comparison ball, `Fg = mg` and `9.8 m/s²` arrows). |

## Verified Account Audit

- **Account ID:** `40e0f33828ef5ea75326f89f707481ed`
- **Active Plans:** `workers_paid`, `r2_paid`, `observability_paid`
- **Containers API:** `200 OK` (enabled and accessible)
- **Queues API:** `200 OK` (enabled and accessible)
- **Existing Production Resources (preserved):**
  - Worker: `manim-app-web-production-pcnkll6bdcqhiuqb`
  - D1: `manim-app-database-production-q5yujpc7hgt4pfuz`
  - R2: `manim-app-videos-production-dungddehrwxwvem3`

## Deployment Steps (Zero Local Docker)

### Step 1: Add Cloudflare secrets to GitHub repo
Open `https://github.com/mmvarma-studio/manim-app/settings/secrets/actions` and add:
- `CLOUDFLARE_ACCOUNT_ID`: `40e0f33828ef5ea75326f89f707481ed`
- `CLOUDFLARE_API_TOKEN`: Your Cloudflare API token (same token used for Alchemy deploys)

### Step 2: Push to `master` (triggers remote image build)
```powershell
git push origin master
```
GitHub Actions workflow **Build & Push Manim Renderer Container Image** will:
1. Build the `linux/amd64` Docker image remotely.
2. Push it to `registry.cloudflare.com/40e0f33828ef5ea75326f89f707481ed/manim-renderer`.
3. Run a smoke test verifying `manim`, `fastapi`, `ffmpeg`, and `ffprobe` inside the image.
4. Print the immutable digest in the job summary:
   `MANIM_CONTAINER_IMAGE=registry.cloudflare.com/40e0f33828ef5ea75326f89f707481ed/manim-renderer@sha256:<digest>`

### Step 3: Deploy the Cloudflare-only stack via Alchemy
Set `MANIM_CONTAINER_IMAGE` (from Step 2) and `RENDER_BACKEND=cloudflare_containers` in `.env`, then run:
```powershell
foreach ($p in @("d:\React_manim\manim-app\.env", "d:\React_manim\manim-app\apps\web\.env")) {
  if (Test-Path $p) {
    Get-Content $p | ForEach-Object {
      $line = $_.Trim()
      if ($line -and -not $line.StartsWith("#")) {
        $idx = $line.IndexOf("=")
        if ($idx -gt 0) {
          [System.Environment]::SetEnvironmentVariable($line.Substring(0, $idx).Trim(), $line.Substring($idx + 1).Trim(), "Process")
        }
      }
    }
  }
}
Set-Location d:\React_manim\manim-app\packages\infra
pnpm exec alchemy deploy --stage production --yes
```
*(No Docker pull/push runs locally because `MANIM_CONTAINER_IMAGE` already points to `registry.cloudflare.com`.)*

### Step 4: Final Laptop-Off Acceptance Test
1. Shut down your laptop completely.
2. On a phone or another device, open `https://manim-app-web-production-pcnkll6bdcqhiuqb.mmvarma.workers.dev/studio`.
3. Submit: `"Explain gravity using a falling apple, Earth, force arrows and real-world animated objects."`
4. Confirm:
   - Status moves `queued` → `analyzing` → `planning` → `generating` → `rendering` → `encoding` → `uploading` → `completed`.
   - Video plays inline straight from R2 and downloads as H.264 MP4.

## Pricing & Limits (Workers Paid — $5/mo base)

- **Included monthly:** 375 vCPU-min active CPU, 25 GiB-hr RAM, 200 GB-hr disk
- **Overage:** `$0.00002/vCPU-s`, `$0.0000025/GiB-s`, `$0.00000007/GB-s`
- **Default container:** `standard-2` (1 vCPU, 6 GiB RAM, 12 GB ephemeral disk), `MAX_CONTAINERS=3`, auto-sleeps after `2m` idle (`scale to zero`).
- **Typical cost:** A ~15s render on `standard-2` uses ~15 vCPU-s (~`$0.0003` active CPU overage if free allowance is exhausted).
- **Known limitation:** LaTeX (`MathTex`) is omitted by default to keep image size ~700 MB and cold starts fast; `factory.py` automatically falls back to Unicode `Text()`. Pass `install_latex=true` in `workflow_dispatch` if full TeXLive is ever required.
