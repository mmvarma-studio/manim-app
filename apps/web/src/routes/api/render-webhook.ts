import { animationJob, videoAsset } from "@manim-app/db/schema/jobs";
import { createFileRoute } from "@tanstack/react-router";
import { eq } from "drizzle-orm";

import { getDb, getRenderWebhookSecret, getVideosBucket } from "../../services";

function timingSafeEqual(a: string, b: string): boolean {
  if (a.length !== b.length || a.length === 0) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

function authorize(request: Request): boolean {
  const expected = getRenderWebhookSecret();
  if (!expected) return false;
  const provided = request.headers.get("x-render-webhook-secret")?.trim() ?? "";
  return timingSafeEqual(provided, expected);
}

const VALID_STATUSES = new Set([
  "queued",
  "analyzing",
  "parsing",
  "planning",
  "generating",
  "rendering",
  "encoding",
  "uploading",
  "completed",
  "failed",
  "cancelled",
]);

function resolutionForPreset(preset: string): "480p" | "720p" | "1080p" {
  if (preset === "1080p30") return "1080p";
  if (preset === "720p30") return "720p";
  return "480p";
}

export const Route = createFileRoute("/api/render-webhook")({
  server: {
    handlers: {
      // GitHub Actions fetches the full job payload (prompt + sceneIR) so inputs stay tiny.
      GET: async ({ request }) => {
        if (!authorize(request)) {
          return new Response("Unauthorized", { status: 401 });
        }
        const jobId = new URL(request.url).searchParams.get("jobId")?.trim() ?? "";
        if (!jobId || !/^[a-zA-Z0-9_-]{1,64}$/.test(jobId)) {
          return Response.json({ error: "Invalid jobId" }, { status: 400 });
        }

        const db = await getDb();
        const [job] = await db
          .select()
          .from(animationJob)
          .where(eq(animationJob.id, jobId))
          .limit(1);

        if (!job) {
          return Response.json({ error: "Job not found" }, { status: 404 });
        }

        let sceneIR: unknown = null;
        try {
          const parsed = JSON.parse(job.sceneIrJson);
          if (parsed && typeof parsed === "object" && "version" in parsed) {
            sceneIR = parsed;
          }
        } catch {
          sceneIR = null;
        }

        return Response.json({
          jobId: job.id,
          prompt: job.prompt,
          style: job.category === "general" ? "general" : "educational",
          resolution: resolutionForPreset(job.preset),
          fps: job.fps,
          width: job.width,
          height: job.height,
          sceneIR,
        });
      },

      // GitHub Actions posts incremental progress/status/error updates.
      POST: async ({ request }) => {
        if (!authorize(request)) {
          return new Response("Unauthorized", { status: 401 });
        }
        const body = (await request.json().catch(() => null)) as {
          jobId?: string;
          status?: string;
          progress?: number;
          error?: string | null;
          durationSec?: number | null;
          width?: number | null;
          height?: number | null;
          fps?: number | null;
        } | null;

        const jobId = body?.jobId?.trim() ?? "";
        if (!jobId || !/^[a-zA-Z0-9_-]{1,64}$/.test(jobId)) {
          return Response.json({ error: "Invalid jobId" }, { status: 400 });
        }

        const db = await getDb();
        const [job] = await db
          .select()
          .from(animationJob)
          .where(eq(animationJob.id, jobId))
          .limit(1);

        if (!job) {
          return Response.json({ error: "Job not found" }, { status: 404 });
        }

        const nextStatus =
          body?.status && VALID_STATUSES.has(body.status) ? body.status : job.status;
        const nextProgress =
          typeof body?.progress === "number"
            ? Math.max(0, Math.min(100, Math.round(body.progress)))
            : job.progress;

        await db
          .update(animationJob)
          .set({
            status: nextStatus,
            progress: nextProgress,
            errorMessage: body?.error !== undefined ? body.error : job.errorMessage,
            durationSec: body?.durationSec ?? job.durationSec,
            width: body?.width || job.width,
            height: body?.height || job.height,
            fps: body?.fps || job.fps,
            completedAt: nextStatus === "completed" ? new Date() : job.completedAt,
          })
          .where(eq(animationJob.id, jobId));

        return Response.json({ ok: true, jobId, status: nextStatus, progress: nextProgress });
      },

      // GitHub Actions uploads the rendered MP4 bytes directly into Cloudflare R2.
      PUT: async ({ request }) => {
        if (!authorize(request)) {
          return new Response("Unauthorized", { status: 401 });
        }
        const url = new URL(request.url);
        const jobId = url.searchParams.get("jobId")?.trim() ?? "";
        if (!jobId || !/^[a-zA-Z0-9_-]{1,64}$/.test(jobId)) {
          return Response.json({ error: "Invalid jobId" }, { status: 400 });
        }

        const bucket = getVideosBucket();
        if (!bucket) {
          return Response.json(
            { error: "R2 VIDEOS_BUCKET binding is not configured" },
            { status: 500 },
          );
        }

        const db = await getDb();
        const [job] = await db
          .select()
          .from(animationJob)
          .where(eq(animationJob.id, jobId))
          .limit(1);

        if (!job) {
          return Response.json({ error: "Job not found" }, { status: 404 });
        }

        const durationSec = Number(url.searchParams.get("durationSec") ?? job.durationSec ?? 0) || 0;
        const width = Number(url.searchParams.get("width") ?? job.width) || job.width;
        const height = Number(url.searchParams.get("height") ?? job.height) || job.height;
        const fps = Number(url.searchParams.get("fps") ?? job.fps) || job.fps;

        const key = `${jobId}.mp4`;
        const buffer = await request.arrayBuffer();
        const sizeBytes = buffer.byteLength;
        if (sizeBytes === 0) {
          return Response.json({ error: "Empty MP4 payload" }, { status: 400 });
        }

        await bucket.put(key, buffer, {
          httpMetadata: { contentType: "video/mp4" },
        });

        await db
          .update(animationJob)
          .set({
            status: "completed",
            progress: 100,
            errorMessage: null,
            durationSec,
            width,
            height,
            fps,
            completedAt: new Date(),
          })
          .where(eq(animationJob.id, jobId));

        const existingAsset = await db
          .select({ id: videoAsset.id })
          .from(videoAsset)
          .where(eq(videoAsset.jobId, jobId))
          .limit(1);

        if (existingAsset.length === 0) {
          await db.insert(videoAsset).values({
            id: `vid_${jobId}`,
            jobId,
            userId: job.userId,
            storageKind: "r2",
            storageKey: key,
            mimeType: "video/mp4",
            sizeBytes,
            durationSec,
            width,
            height,
            fps,
          });
        }

        return Response.json({ ok: true, jobId, key, sizeBytes });
      },
    },
  },
});
