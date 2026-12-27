import { DurableObject } from "cloudflare:workers";

export type RenderQueueMessage = {
  jobId: string;
  enqueuedAt?: number;
};

type AnimationJobRow = {
  id: string;
  user_id: string;
  prompt: string;
  category: string;
  preset: string;
  status: string;
  progress: number;
  scene_ir_json: string;
  duration_sec: number | null;
  width: number;
  height: number;
  fps: number;
};

type ContainerJobState = {
  jobId: string;
  status: string;
  progress: number;
  durationSec?: number | null;
  width?: number | null;
  height?: number | null;
  fps?: number | null;
  sizeBytes?: number | null;
  error?: string | null;
};

export interface Env {
  DB: D1Database;
  VIDEOS_BUCKET: R2Bucket;
  MANIM_RENDERER_DO: DurableObjectNamespace<ManimRendererDO>;
  RENDER_INTERNAL_API_KEY?: string;
  MAX_CONTAINERS?: string;
  CONTAINER_INSTANCE_TYPE?: "standard-1" | "standard-2" | "standard-3" | "standard-4";
  CONTAINER_INACTIVITY_MS?: string;
  RENDER_TIMEOUT_MS?: string;
  RENDER_DLQ_NAME?: string;
}

const TERMINAL_STATUSES = new Set(["completed", "failed", "cancelled"]);
const CONTAINER_PORT = 8000;
const HEALTH_POLL_INTERVAL_MS = 1500;
const HEALTH_TIMEOUT_MS = 90_000;
const JOB_POLL_INTERVAL_MS = 2000;
const DEFAULT_INACTIVITY_MS = 120_000;
const DEFAULT_RENDER_TIMEOUT_MS = 300_000;
const DEFAULT_MAX_CONTAINERS = 3;

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function hashSlot(input: string, slots: number): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h) % Math.max(1, slots);
}

function resolutionForPreset(preset: string): "480p" | "720p" | "1080p" {
  if (preset === "1080p30") return "1080p";
  if (preset === "720p30") return "720p";
  return "480p";
}

function safeJsonSceneIR(raw: string): Record<string, unknown> | null {
  try {
    const parsed = JSON.parse(raw) as unknown;
    if (parsed && typeof parsed === "object" && "version" in parsed && "scenes" in parsed) {
      return parsed as Record<string, unknown>;
    }
  } catch {
    // ignore malformed or prompt-only placeholders
  }
  return null;
}

function logEvent(event: string, data: Record<string, unknown>): void {
  console.log(JSON.stringify({ ts: new Date().toISOString(), component: "renderer-worker", event, ...data }));
}

async function getJobRow(db: D1Database, jobId: string): Promise<AnimationJobRow | null> {
  return db
    .prepare(
      `SELECT id, user_id, prompt, category, preset, status, progress, scene_ir_json, duration_sec, width, height, fps
       FROM animation_job WHERE id = ?1 LIMIT 1`,
    )
    .bind(jobId)
    .first<AnimationJobRow>();
}

async function updateJob(
  db: D1Database,
  jobId: string,
  fields: {
    status?: string;
    progress?: number;
    errorMessage?: string | null;
    durationSec?: number | null;
    width?: number;
    height?: number;
    fps?: number;
    completed?: boolean;
  },
): Promise<void> {
  const now = Date.now();
  const sets: string[] = ["updated_at = ?1"];
  const params: unknown[] = [now];
  let idx = 2;

  if (fields.status !== undefined) {
    sets.push(`status = ?${idx++}`);
    params.push(fields.status);
  }
  if (fields.progress !== undefined) {
    sets.push(`progress = ?${idx++}`);
    params.push(Math.max(0, Math.min(100, Math.round(fields.progress))));
  }
  if (fields.errorMessage !== undefined) {
    sets.push(`error_message = ?${idx++}`);
    params.push(fields.errorMessage);
  }
  if (fields.durationSec !== undefined) {
    sets.push(`duration_sec = ?${idx++}`);
    params.push(fields.durationSec);
  }
  if (fields.width !== undefined && fields.width > 0) {
    sets.push(`width = ?${idx++}`);
    params.push(fields.width);
  }
  if (fields.height !== undefined && fields.height > 0) {
    sets.push(`height = ?${idx++}`);
    params.push(fields.height);
  }
  if (fields.fps !== undefined && fields.fps > 0) {
    sets.push(`fps = ?${idx++}`);
    params.push(fields.fps);
  }
  if (fields.completed) {
    sets.push(`completed_at = ?${idx++}`);
    params.push(now);
  }

  params.push(jobId);
  await db
    .prepare(`UPDATE animation_job SET ${sets.join(", ")} WHERE id = ?${idx}`)
    .bind(...params)
    .run();
}

async function upsertVideoAsset(
  db: D1Database,
  row: {
    jobId: string;
    userId: string;
    storageKey: string;
    sizeBytes: number;
    durationSec: number;
    width: number;
    height: number;
    fps: number;
  },
): Promise<void> {
  await db
    .prepare(
      `INSERT INTO video_asset (id, job_id, user_id, storage_kind, storage_key, mime_type, size_bytes, duration_sec, width, height, fps, created_at)
       VALUES (?1, ?2, ?3, 'r2', ?4, 'video/mp4', ?5, ?6, ?7, ?8, ?9, ?10)
       ON CONFLICT(job_id) DO UPDATE SET
         storage_kind = 'r2',
         storage_key = excluded.storage_key,
         size_bytes = excluded.size_bytes,
         duration_sec = excluded.duration_sec,
         width = excluded.width,
         height = excluded.height,
         fps = excluded.fps`,
    )
    .bind(
      `vid_${row.jobId}`,
      row.jobId,
      row.userId,
      row.storageKey,
      row.sizeBytes,
      row.durationSec,
      row.width,
      row.height,
      row.fps,
      Date.now(),
    )
    .run();
}

function buildAuthHeaders(apiKey: string, includeJson = false): Record<string, string> {
  const headers: Record<string, string> = {};
  if (includeJson) {
    headers["Content-Type"] = "application/json";
  }
  if (apiKey) {
    headers["X-Renderer-Api-Key"] = apiKey;
    headers["X-Manim-Api-Key"] = apiKey;
  }
  return headers;
}

export class ManimRendererDO extends DurableObject<Env> {
  private getApiKey(): string {
    return (this.env.RENDER_INTERNAL_API_KEY ?? "").trim();
  }

  private getInstanceType(): "standard-1" | "standard-2" | "standard-3" | "standard-4" {
    const raw = this.env.CONTAINER_INSTANCE_TYPE;
    if (raw === "standard-1" || raw === "standard-2" || raw === "standard-3" || raw === "standard-4") {
      return raw;
    }
    return "standard-2";
  }

  private async ensureContainerReady(): Promise<Fetcher> {
    const container = this.ctx.container;
    if (!container) {
      throw new Error("Durable Object container runtime is unavailable on this binding.");
    }

    const imageRef = container.images.ManimRenderer;
    if (!imageRef) {
      throw new Error("Container image 'ManimRenderer' is not bound to ManimRendererDO.");
    }

    const inactivityMs = Number(this.env.CONTAINER_INACTIVITY_MS) || DEFAULT_INACTIVITY_MS;
    const apiKey = this.getApiKey();

    if (!container.running) {
      logEvent("container_starting", { instance: this.getInstanceType(), imageRef });
      container.start({
        image: imageRef,
        instance: this.getInstanceType(),
        enableInternet: false,
        env: {
          PYTHONUNBUFFERED: "1",
          MANIM_CONTAINER_MODE: "1",
          RENDERER_API_KEY: apiKey,
          MANIM_SERVICE_API_KEY: apiKey,
          MAX_CONCURRENT_RENDERS: "2",
          RENDER_TIMEOUT_SEC: "240",
        },
      });
    }

    await container.setInactivityTimeout(inactivityMs);
    const port = container.getTcpPort(CONTAINER_PORT);

    const deadline = Date.now() + HEALTH_TIMEOUT_MS;
    let lastError = "Container health check timed out.";
    while (Date.now() < deadline) {
      if (!container.running) {
        throw new Error("Manim renderer container exited during startup.");
      }
      try {
        const res = await port.fetch("http://container/health", { method: "GET" });
        if (res.ok) {
          logEvent("container_ready", { instance: this.getInstanceType() });
          return port;
        }
        lastError = `Health returned HTTP ${res.status}`;
      } catch (err) {
        lastError = err instanceof Error ? err.message : String(err);
      }
      await sleep(HEALTH_POLL_INTERVAL_MS);
    }

    throw new Error(`Manim renderer container failed to become ready: ${lastError}`);
  }

  private async cleanupArtifacts(port: Fetcher, jobId: string): Promise<void> {
    try {
      await port.fetch(`http://container/api/jobs/${encodeURIComponent(jobId)}/artifacts`, {
        method: "DELETE",
        headers: buildAuthHeaders(this.getApiKey()),
      });
    } catch {
      // Ephemeral cleanup is best-effort.
    }
  }

  async runJob(jobId: string): Promise<{ status: string; retryable: boolean; error?: string }> {
    const row = await getJobRow(this.env.DB, jobId);
    if (!row) {
      logEvent("job_missing", { jobId });
      return { status: "missing", retryable: false };
    }
    if (TERMINAL_STATUSES.has(row.status)) {
      logEvent("job_already_terminal", { jobId, status: row.status });
      return { status: row.status, retryable: false };
    }

    const timeoutMs = Number(this.env.RENDER_TIMEOUT_MS) || DEFAULT_RENDER_TIMEOUT_MS;
    const apiKey = this.getApiKey();

    let port: Fetcher;
    try {
      await updateJob(this.env.DB, jobId, { status: "analyzing", progress: 4, errorMessage: null });
      port = await this.ensureContainerReady();
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      logEvent("container_start_error", { jobId, error: msg });
      await updateJob(this.env.DB, jobId, { status: "queued", progress: 0, errorMessage: msg });
      return { status: "failed", retryable: true, error: msg };
    }

    try {
      const generatePayload = {
        jobId: row.id,
        prompt: row.prompt,
        resolution: resolutionForPreset(row.preset),
        fps: Math.max(15, Math.min(30, row.fps || 15)),
        style: row.category === "general" ? "general" : "educational",
        sceneIR: safeJsonSceneIR(row.scene_ir_json),
      };

      const startRes = await port.fetch("http://container/api/generate", {
        method: "POST",
        headers: buildAuthHeaders(apiKey, true),
        body: JSON.stringify(generatePayload),
      });

      if (!startRes.ok) {
        const errText = (await startRes.text()).slice(0, 400);
        const retryable = startRes.status >= 500 || startRes.status === 429;
        if (!retryable) {
          await updateJob(this.env.DB, jobId, {
            status: "failed",
            progress: 0,
            errorMessage: `Renderer rejected job (${startRes.status}): ${errText}`,
          });
        }
        return { status: "failed", retryable, error: errText };
      }

      const deadline = Date.now() + timeoutMs;
      let lastSnapshot = "";
      let finalState: ContainerJobState | null = null;

      while (Date.now() < deadline) {
        await sleep(JOB_POLL_INTERVAL_MS);

        // Honor cancellation triggered by the user in D1.
        const current = await this.env.DB
          .prepare("SELECT status FROM animation_job WHERE id = ?1 LIMIT 1")
          .bind(jobId)
          .first<{ status: string }>();

        if (!current || current.status === "cancelled") {
          await port.fetch(`http://container/api/jobs/${encodeURIComponent(jobId)}/cancel`, {
            method: "POST",
            headers: buildAuthHeaders(apiKey),
          });
          await this.cleanupArtifacts(port, jobId);
          logEvent("job_cancelled", { jobId });
          return { status: "cancelled", retryable: false };
        }

        const statusRes = await port.fetch(
          `http://container/api/jobs/${encodeURIComponent(jobId)}`,
          { method: "GET", headers: buildAuthHeaders(apiKey) },
        );

        if (statusRes.status === 404) {
          const msg = "Container restarted and lost in-flight render state.";
          return { status: "failed", retryable: true, error: msg };
        }
        if (!statusRes.ok) {
          throw new Error(`Container status check returned HTTP ${statusRes.status}.`);
        }

        const state = (await statusRes.json()) as ContainerJobState;
        finalState = state;
        const snapshot = `${state.status}:${state.progress}`;
        if (snapshot !== lastSnapshot && state.status !== "completed") {
          await updateJob(this.env.DB, jobId, {
            status: state.status,
            progress: state.progress,
            errorMessage: state.error ?? null,
            durationSec: state.durationSec ?? undefined,
            width: state.width ?? undefined,
            height: state.height ?? undefined,
            fps: state.fps ?? undefined,
          });
          lastSnapshot = snapshot;
        }

        if (TERMINAL_STATUSES.has(state.status)) {
          break;
        }
      }

      if (!finalState) {
        throw new Error("Container render loop exited without state.");
      }

      if (finalState.status === "cancelled") {
        await updateJob(this.env.DB, jobId, {
          status: "cancelled",
          progress: 0,
          errorMessage: "Cancelled.",
        });
        await this.cleanupArtifacts(port, jobId);
        return { status: "cancelled", retryable: false };
      }

      if (finalState.status !== "completed") {
        const errMsg = finalState.error || `Render timed out after ${Math.round(timeoutMs / 1000)}s.`;
        await updateJob(this.env.DB, jobId, {
          status: "failed",
          progress: 0,
          errorMessage: errMsg.slice(0, 500),
        });
        await this.cleanupArtifacts(port, jobId);
        return { status: "failed", retryable: false, error: errMsg };
      }

      await updateJob(this.env.DB, jobId, { status: "uploading", progress: 94 });

      const videoRes = await port.fetch(
        `http://container/api/videos/${encodeURIComponent(jobId)}`,
        { method: "GET", headers: buildAuthHeaders(apiKey) },
      );

      if (!videoRes.ok) {
        throw new Error(`Failed to fetch rendered MP4 from container (HTTP ${videoRes.status}).`);
      }

      const mp4Bytes = await videoRes.arrayBuffer();
      if (mp4Bytes.byteLength === 0) {
        throw new Error("Rendered MP4 payload was empty.");
      }

      const r2Key = `${jobId}.mp4`;
      await this.env.VIDEOS_BUCKET.put(r2Key, mp4Bytes, {
        httpMetadata: { contentType: "video/mp4" },
      });

      const durationSec = finalState.durationSec ?? row.duration_sec ?? 0;
      const width = finalState.width || row.width;
      const height = finalState.height || row.height;
      const fps = finalState.fps || row.fps;

      await upsertVideoAsset(this.env.DB, {
        jobId: row.id,
        userId: row.user_id,
        storageKey: r2Key,
        sizeBytes: mp4Bytes.byteLength,
        durationSec,
        width,
        height,
        fps,
      });

      await updateJob(this.env.DB, jobId, {
        status: "completed",
        progress: 100,
        errorMessage: null,
        durationSec,
        width,
        height,
        fps,
        completed: true,
      });

      await this.cleanupArtifacts(port, jobId);
      logEvent("job_completed", { jobId, sizeBytes: mp4Bytes.byteLength, durationSec, width, height, fps });
      return { status: "completed", retryable: false };
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      logEvent("job_error", { jobId, error: msg });
      await this.cleanupArtifacts(port, jobId);
      return { status: "failed", retryable: true, error: msg };
    }
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        status: "ok",
        service: "manim-renderer-worker",
        maxContainers: Number(env.MAX_CONTAINERS) || DEFAULT_MAX_CONTAINERS,
      });
    }
    return new Response("Not Found", { status: 404 });
  },

  async queue(batch: MessageBatch<RenderQueueMessage>, env: Env): Promise<void> {
    const isDlq = Boolean(env.RENDER_DLQ_NAME && batch.queue === env.RENDER_DLQ_NAME);
    const maxContainers = Number(env.MAX_CONTAINERS) || DEFAULT_MAX_CONTAINERS;

    for (const message of batch.messages) {
      const jobId = message.body?.jobId?.trim();
      if (!jobId || !/^[a-zA-Z0-9_-]{1,64}$/.test(jobId)) {
        logEvent("queue_invalid_message", { queue: batch.queue, body: message.body });
        message.ack();
        continue;
      }

      if (isDlq) {
        logEvent("dlq_received", { jobId, attempts: message.attempts });
        await updateJob(env.DB, jobId, {
          status: "failed",
          progress: 0,
          errorMessage: "Render job failed after maximum retries in Cloudflare Container.",
        });
        message.ack();
        continue;
      }

      const slot = hashSlot(jobId, maxContainers);
      const stub = env.MANIM_RENDERER_DO.get(env.MANIM_RENDERER_DO.idFromName(`renderer-slot-${slot}`));

      try {
        const result = await stub.runJob(jobId);
        if (result.retryable && message.attempts < 3) {
          logEvent("queue_retry", { jobId, slot, attempts: message.attempts, error: result.error });
          message.retry({ delaySeconds: 15 });
        } else {
          if (result.retryable) {
            await updateJob(env.DB, jobId, {
              status: "failed",
              progress: 0,
              errorMessage: (result.error || "Container render failed after retries.").slice(0, 500),
            });
          }
          message.ack();
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        logEvent("queue_exception", { jobId, slot, attempts: message.attempts, error: msg });
        if (message.attempts < 3) {
          message.retry({ delaySeconds: 15 });
        } else {
          await updateJob(env.DB, jobId, {
            status: "failed",
            progress: 0,
            errorMessage: msg.slice(0, 500),
          });
          message.ack();
        }
      }
    }
  },
};
