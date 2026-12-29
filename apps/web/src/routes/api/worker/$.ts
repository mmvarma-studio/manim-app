import { jsonNoStore } from "@manim-app/auth/site-access";
import { renderQueueJob } from "@manim-app/db/schema/ecosystem";
import { createFileRoute } from "@tanstack/react-router";
import { and, asc, eq, lt, or } from "drizzle-orm";

import { getRendererConfig } from "../../../context";
import { getDb, getVideosBucket } from "../../../services";

const encoder = new TextEncoder();
const DEFAULT_LEASE_MS = 120_000;

function timingSafeEqualString(a: string, b: string): boolean {
  const bufA = encoder.encode(a);
  const bufB = encoder.encode(b);
  const maxLen = Math.max(bufA.length, bufB.length);
  let diff = bufA.length ^ bufB.length;
  for (let i = 0; i < maxLen; i += 1) {
    diff |= (bufA[i] ?? 0) ^ (bufB[i] ?? 0);
  }
  return diff === 0;
}

function authorizeWorker(request: Request): boolean {
  const expected = (process.env.WORKER_API_KEY ?? getRendererConfig().apiKey ?? "").trim();
  if (!expected) return false;
  const provided = (
    request.headers.get("x-worker-api-key") ??
    request.headers.get("x-renderer-api-key") ??
    ""
  ).trim();
  return Boolean(provided) && timingSafeEqualString(provided, expected);
}

/**
 * Durable D1/SQLite lease-based job queue HTTP endpoints for non-Docker Linux workers.
 * Eliminates mandatory reliance on Cloudflare Queues.
 */
async function handleWorkerRequest(request: Request, splat: string): Promise<Response> {
  if (!authorizeWorker(request)) {
    return jsonNoStore({ error: "Unauthorized worker" }, { status: 401 });
  }
  const db = await getDb();
  const route = splat.replace(/^\/+|\/+$/g, "");
  const now = Date.now();

  if (request.method === "POST" && route === "claim") {
    const body = (await request.json().catch(() => ({}))) as { workerId?: string; leaseMs?: number };
    const workerId = String(body.workerId || "linux-worker-1").slice(0, 80);
    const leaseMs = Math.max(30_000, Math.min(600_000, Number(body.leaseMs || DEFAULT_LEASE_MS)));

    const candidates = await db
      .select()
      .from(renderQueueJob)
      .where(
        or(
          eq(renderQueueJob.status, "queued"),
          and(eq(renderQueueJob.status, "claimed"), lt(renderQueueJob.leaseExpiresAt, now)),
        ),
      )
      .orderBy(asc(renderQueueJob.priority), asc(renderQueueJob.createdAt))
      .limit(1);

    const job = candidates[0];
    if (!job) {
      return jsonNoStore({ job: null });
    }

    const updated = await db
      .update(renderQueueJob)
      .set({
        status: "claimed",
        workerId,
        leaseExpiresAt: now + leaseMs,
        heartbeatAt: now,
        attempts: job.attempts + 1,
        startedAt: job.startedAt ?? new Date(now),
      })
      .where(and(eq(renderQueueJob.id, job.id), or(eq(renderQueueJob.status, "queued"), lt(renderQueueJob.leaseExpiresAt, now))))
      .returning();

    if (!updated.length) {
      return jsonNoStore({ job: null });
    }
    return jsonNoStore({ job: updated[0] });
  }

  if (request.method === "POST" && route === "heartbeat") {
    const body = (await request.json()) as { jobId: string; workerId: string; progress?: number; status?: string };
    const [row] = await db
      .select({ cancelRequested: renderQueueJob.cancelRequested })
      .from(renderQueueJob)
      .where(eq(renderQueueJob.id, body.jobId))
      .limit(1);
    if (!row) return jsonNoStore({ error: "Job not found" }, { status: 404 });
    await db
      .update(renderQueueJob)
      .set({
        heartbeatAt: now,
        leaseExpiresAt: now + DEFAULT_LEASE_MS,
        ...(body.progress !== undefined ? { progress: body.progress } : {}),
        ...(body.status ? { status: body.status } : {}),
      })
      .where(and(eq(renderQueueJob.id, body.jobId), eq(renderQueueJob.workerId, body.workerId)));
    return jsonNoStore({ ok: true, cancelRequested: Boolean(row.cancelRequested) });
  }

  if (request.method === "POST" && route === "complete") {
    const body = (await request.json()) as {
      jobId: string;
      result: Record<string, unknown>;
      peakRamMb?: number;
      renderSpeedFps?: number;
    };
    await db
      .update(renderQueueJob)
      .set({
        status: "completed",
        progress: 100,
        resultJson: JSON.stringify(body.result),
        peakRamMb: body.peakRamMb ?? null,
        renderSpeedFps: body.renderSpeedFps ?? null,
        completedAt: new Date(now),
        leaseExpiresAt: null,
      })
      .where(eq(renderQueueJob.id, body.jobId));
    return jsonNoStore({ ok: true });
  }

  if (request.method === "POST" && route === "fail") {
    const body = (await request.json()) as {
      jobId: string;
      errorCode?: string;
      errorMessage: string;
      retryable?: boolean;
    };
    const [row] = await db
      .select({ attempts: renderQueueJob.attempts, maxAttempts: renderQueueJob.maxAttempts })
      .from(renderQueueJob)
      .where(eq(renderQueueJob.id, body.jobId))
      .limit(1);
    const shouldRetry = Boolean(body.retryable && row && row.attempts < row.maxAttempts);
    await db
      .update(renderQueueJob)
      .set({
        status: shouldRetry ? "queued" : "failed",
        errorCode: body.errorCode ?? "INTERNAL",
        errorMessage: body.errorMessage.slice(0, 1000),
        leaseExpiresAt: null,
        workerId: null,
      })
      .where(eq(renderQueueJob.id, body.jobId));
    return jsonNoStore({ ok: true, requeued: shouldRetry });
  }

  if (request.method === "PUT" && route.startsWith("upload/")) {
    const parts = route.split("/");
    const jobId = parts[1];
    const filename = parts.slice(2).join("/").replace(/[^a-zA-Z0-9._-]/g, "_");
    if (!jobId || !filename) {
      return jsonNoStore({ error: "Invalid upload target" }, { status: 400 });
    }
    const bucket = getVideosBucket();
    if (!bucket) {
      return jsonNoStore({ error: "R2 storage bucket not configured" }, { status: 503 });
    }
    const storageKey = `v2/${jobId}/${filename}`;
    await bucket.put(storageKey, request.body, {
      httpMetadata: {
        contentType: request.headers.get("content-type") ?? "application/octet-stream",
      },
    });
    return jsonNoStore({ ok: true, storageKey });
  }

  return jsonNoStore({ error: "Unknown worker endpoint" }, { status: 404 });
}

export const Route = createFileRoute("/api/worker/$")({
  server: {
    handlers: {
      POST: ({ request, params }) => handleWorkerRequest(request, params._splat ?? ""),
      PUT: ({ request, params }) => handleWorkerRequest(request, params._splat ?? ""),
    },
  },
});
