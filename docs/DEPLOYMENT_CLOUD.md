# Cloud Deployment Guide (No Docker · Durable DB Job Queue)

## 1. Web Frontend (Cloudflare Workers + D1 + R2)
1. Apply Drizzle migrations (`pnpm db:generate` then deploy via Alchemy):
   ```powershell
   cd packages/infra
   pnpm exec alchemy deploy --stage production --yes
   ```
2. `ENABLE_LEGACY_CF_CONTAINERS` defaults to unset (`false`) so Cloudflare Queues & Docker Containers are **not** required.
3. Configure `RENDER_BACKEND=db_worker` and set a strong `MANIM_SERVICE_API_KEY` (used as `WORKER_API_KEY`).

## 2. Remote Linux Compute Worker (Ubuntu/Debian VM, No Docker)
1. Clone the repo to `/opt/universal-animation-ecosystem`.
2. Run the turnkey installer:
   ```bash
   sudo bash /opt/universal-animation-ecosystem/services/cloud-worker/install-worker.sh
   ```
   Pass `INSTALL_LATEX=true` only if you want optional TeXLive `MathTex` rendering.
3. Create `/etc/manim-worker.env`:
   ```ini
   CLOUD_WEB_BASE_URL=https://<your-cloudflare-worker-domain>
   WORKER_API_KEY=<matching-strong-secret>
   WORKER_ID=linux-vm-1
   POLL_INTERVAL_SEC=5
   ALLOW_CUSTOM_PYTHON=false
   ```
4. Start the daemon:
   ```bash
   sudo systemctl enable --now manim-cloud-worker
   sudo journalctl -u manim-cloud-worker -f
   ```

## 3. Laptop-Off Verification
1. Switch off your local laptop completely.
2. Open `/workspace` or `/batch` from another device, submit `"Explain gravity by showing an object falling toward Earth."`.
3. Confirm the job transitions `queued` → `claimed` → `rendering` → `completed` and plays back from R2.
