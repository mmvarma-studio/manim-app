import { ensureGuestStudioUser } from "@manim-app/auth/site-access";
import { animationJob, videoAsset } from "@manim-app/db/schema/jobs";
import {
  CategorySchema,
  RenderPresetIdSchema,
  planPromptToSceneIR,
  type ParseWarning,
} from "@manim-app/scene-engine";
import { TRPCError } from "@trpc/server";
import { and, desc, eq } from "drizzle-orm";
import { z } from "zod";

import { publicProcedure, router } from "../index";

const studioJobProcedure = publicProcedure.use(async ({ ctx, next }) => {
  const userId = ctx.session?.user.id ?? (await ensureGuestStudioUser(ctx.db));
  return next({
    ctx: {
      ...ctx,
      ownerId: userId,
    },
  });
});
import {
  cancelRendererJob,
  checkRendererHealth,
  deleteRendererJob,
  dispatchGitHubActionsJob,
  getMissingRendererConfigKeys,
  getRendererJob,
  getRendererScenes,
  submitRendererJob,
  type RendererConfig,
} from "../renderer-client";

const ACTIVE_STATUSES = new Set([
  "queued",
  "analyzing",
  "parsing",
  "planning",
  "generating",
  "rendering",
  "encoding",
  "uploading",
]);

type JobRow = typeof animationJob.$inferSelect;

function serializeJob(row: JobRow, backend: RendererConfig["backend"] = "local") {
  let warnings: ParseWarning[] = [];
  try {
    warnings = JSON.parse(row.warningsJson) as ParseWarning[];
  } catch {
    warnings = [];
  }

  let sceneIr: Record<string, unknown> | null = null;
  try {
    const parsed = JSON.parse(row.sceneIrJson) as unknown;
    if (parsed && typeof parsed === "object" && "version" in parsed && "scenes" in parsed) {
      sceneIr = parsed as Record<string, unknown>;
    }
  } catch {
    sceneIr = null;
  }

  const useBrowserPlayer =
    backend === "browser" ||
    (row.status === "completed" &&
      Boolean(sceneIr) &&
      backend !== "local" &&
      backend !== "github_actions" &&
      backend !== "cloudflare_containers");

  return {
    id: row.id,
    prompt: row.prompt,
    category: row.category,
    preset: row.preset,
    status: row.status,
    progress: row.progress,
    title: row.title,
    summary: row.summary,
    warnings,
    sceneIr,
    renderMode: useBrowserPlayer ? ("browser" as const) : ("server" as const),
    errorMessage: row.errorMessage,
    durationSec: row.durationSec,
    width: row.width,
    height: row.height,
    fps: row.fps,
    videoUrl: row.status === "completed" && !useBrowserPlayer ? `/api/videos/${row.id}` : null,
    downloadUrl:
      row.status === "completed" && !useBrowserPlayer ? `/api/videos/${row.id}?download=1` : null,
    createdAt: row.createdAt,
    updatedAt: row.updatedAt,
    completedAt: row.completedAt,
  };
}

async function reconcileJob(
  db: Parameters<typeof publicProcedure.query>[0] extends never ? never : any,
  renderer: RendererConfig,
  row: JobRow,
): Promise<JobRow> {
  if (!ACTIVE_STATUSES.has(row.status)) {
    return row;
  }
  if (
    renderer.backend === "github_actions" ||
    renderer.backend === "cloudflare_containers" ||
    renderer.backend === "browser"
  ) {
    // Async cloud backends update D1 directly; browser mode completes instantly with SceneIR.
    return row;
  }

  let remote;
  try {
    remote = await getRendererJob(renderer, row.id);
  } catch {
    return row;
  }

  if (!remote) {
    return row;
  }

  const completedAt =
    remote.status === "completed"
      ? remote.completedAt
        ? new Date(remote.completedAt)
        : new Date()
      : null;

  await db
    .update(animationJob)
    .set({
      status: remote.status,
      progress: remote.progress,
      errorMessage: remote.error,
      durationSec: remote.durationSec ?? row.durationSec,
      width: remote.width || row.width,
      height: remote.height || row.height,
      fps: remote.fps || row.fps,
      completedAt,
    })
    .where(eq(animationJob.id, row.id));

  if (remote.status === "completed") {
    const existingAsset = await db
      .select({ id: videoAsset.id })
      .from(videoAsset)
      .where(eq(videoAsset.jobId, row.id))
      .limit(1);

    if (existingAsset.length === 0) {
      await db.insert(videoAsset).values({
        id: `vid_${row.id}`,
        jobId: row.id,
        userId: row.userId,
        storageKind: "local",
        storageKey: `${row.id}.mp4`,
        mimeType: "video/mp4",
        sizeBytes: remote.sizeBytes ?? 0,
        durationSec: remote.durationSec ?? 0,
        width: remote.width || row.width,
        height: remote.height || row.height,
        fps: remote.fps || row.fps,
      });
    }
  }

  const [updated] = await db
    .select()
    .from(animationJob)
    .where(eq(animationJob.id, row.id))
    .limit(1);

  return updated ?? row;
}

export const jobsRouter = router({
  health: publicProcedure.query(async ({ ctx }) => {
    const missingConfig = getMissingRendererConfigKeys(ctx.renderer);
    const health = await checkRendererHealth(ctx.renderer);
    if (!health) {
      return {
        online: false as const,
        url: ctx.renderer.baseUrl,
        missingConfig,
        latexAvailable: false,
        ffmpegAvailable: false,
        activeRenders: 0,
        queuedRenders: 0,
        maxConcurrentRenders: 0,
      };
    }
    return {
      online: true as const,
      url: ctx.renderer.baseUrl,
      missingConfig,
      latexAvailable: health.latexAvailable,
      ffmpegAvailable: health.ffmpegAvailable,
      activeRenders: health.activeRenders,
      queuedRenders: health.queuedRenders,
      maxConcurrentRenders: health.maxConcurrentRenders,
    };
  }),

  preview: publicProcedure
    .input(
      z.object({
        prompt: z.string().max(1200),
        category: CategorySchema.optional(),
        preset: RenderPresetIdSchema.optional(),
      }),
    )
    .query(({ input }) => {
      return planPromptToSceneIR(input.prompt, {
        category: input.category,
        preset: input.preset ?? "480p15",
      });
    }),

  create: studioJobProcedure
    .input(
      z.object({
        prompt: z.string().min(1).max(30000),
        category: CategorySchema.optional(),
        preset: RenderPresetIdSchema.default("480p15"),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const missingConfig = getMissingRendererConfigKeys(ctx.renderer);
      if (missingConfig.length > 0) {
        throw new TRPCError({
          code: "PRECONDITION_FAILED",
          message: `GitHub Actions renderer is not configured. Missing: ${missingConfig.join(", ")}. Run setup-github-renderer.ps1 and redeploy.`,
        });
      }

      const trimmed = input.prompt.trim();
      const plan = planPromptToSceneIR(trimmed, {
        category: input.category,
        preset: input.preset,
      });

      const jobId = `job_${crypto.randomUUID().replace(/-/g, "").slice(0, 16)}`;
      const presetRes =
        input.preset === "1080p30"
          ? { resolution: "1080p" as const, width: 1920, height: 1080, fps: 30 }
          : input.preset === "720p30"
            ? { resolution: "720p" as const, width: 1280, height: 720, fps: 30 }
            : { resolution: "480p" as const, width: 854, height: 480, fps: 15 };

      const title = plan.ok
        ? plan.sceneIR.title
        : trimmed.slice(0, 64).replace(/[.!?]+$/, "") || "Manim Video";
      const summary = plan.ok
        ? plan.sceneIR.summary
        : "Concept-analyzed deterministically by Python Manim Studio engine.";

      await ctx.db.insert(animationJob).values({
        id: jobId,
        userId: ctx.ownerId,
        prompt: trimmed,
        category: input.category ?? (plan.ok ? plan.sceneIR.category : "educational"),
        preset: input.preset,
        status: ctx.renderer.backend === "browser" ? "completed" : "queued",
        progress: ctx.renderer.backend === "browser" ? 100 : 0,
        title,
        summary,
        sceneIrJson: JSON.stringify(plan.ok ? plan.sceneIR : { prompt: trimmed }),
        warningsJson: JSON.stringify(plan.ok ? plan.sceneIR.warnings : []),
        durationSec: plan.ok ? plan.diagnostics.estimatedDurationSec : 4,
        width: presetRes.width,
        height: presetRes.height,
        fps: presetRes.fps,
        completedAt: ctx.renderer.backend === "browser" ? new Date() : null,
      });

      if (ctx.renderer.backend !== "browser") {
        try {
          if (ctx.renderer.backend === "cloudflare_containers") {
            if (!ctx.renderer.renderQueue) {
              throw new Error("RENDER_QUEUE binding is not configured on this Worker.");
            }
            await ctx.renderer.renderQueue.send({
              jobId,
              enqueuedAt: Date.now(),
            });
          } else if (ctx.renderer.backend === "github_actions") {
            await dispatchGitHubActionsJob(ctx.renderer, jobId, {
              resolution: presetRes.resolution,
              fps: presetRes.fps,
              style: input.category ?? "educational",
            });
          } else {
            await submitRendererJob(ctx.renderer, jobId, trimmed, {
              resolution: presetRes.resolution,
              fps: presetRes.fps,
              style: input.category ?? "educational",
              sceneIR: plan.ok ? plan.sceneIR : null,
            });
          }
        } catch (err) {
          const message =
            err instanceof Error ? err.message : "Could not connect to FastAPI renderer service.";
          await ctx.db
            .update(animationJob)
            .set({ status: "failed", errorMessage: message })
            .where(eq(animationJob.id, jobId));
          throw new TRPCError({
            code: "INTERNAL_SERVER_ERROR",
            message: `Renderer unavailable: ${message}`,
          });
        }
      }

      const [row] = await ctx.db
        .select()
        .from(animationJob)
        .where(eq(animationJob.id, jobId))
        .limit(1);

      if (!row) {
        throw new TRPCError({ code: "INTERNAL_SERVER_ERROR", message: "Job record missing." });
      }
      return serializeJob(row, ctx.renderer.backend);
    }),

  get: studioJobProcedure
    .input(z.object({ id: z.string().min(1).max(64) }))
    .query(async ({ ctx, input }) => {
      const [row] = await ctx.db
        .select()
        .from(animationJob)
        .where(and(eq(animationJob.id, input.id), eq(animationJob.userId, ctx.ownerId)))
        .limit(1);

      if (!row) {
        throw new TRPCError({ code: "NOT_FOUND", message: "Animation job not found." });
      }

      const reconciled = await reconcileJob(ctx.db, ctx.renderer, row);
      return serializeJob(reconciled, ctx.renderer.backend);
    }),

  scenes: studioJobProcedure
    .input(z.object({ id: z.string().min(1).max(64) }))
    .query(async ({ ctx, input }) => {
      const [row] = await ctx.db
        .select({ id: animationJob.id })
        .from(animationJob)
        .where(and(eq(animationJob.id, input.id), eq(animationJob.userId, ctx.ownerId)))
        .limit(1);

      if (
        !row ||
        ctx.renderer.backend === "github_actions" ||
        ctx.renderer.backend === "cloudflare_containers" ||
        ctx.renderer.backend === "browser"
      ) {
        return [];
      }
      return getRendererScenes(ctx.renderer, row.id);
    }),

  list: studioJobProcedure
    .input(z.object({ limit: z.number().int().min(1).max(50).default(24) }).optional())
    .query(async ({ ctx, input }) => {
      const limit = input?.limit ?? 24;
      const rows = await ctx.db
        .select()
        .from(animationJob)
        .where(eq(animationJob.userId, ctx.ownerId))
        .orderBy(desc(animationJob.createdAt))
        .limit(limit);

      const synced = await Promise.all(
        rows.map((row) =>
          ACTIVE_STATUSES.has(row.status) ? reconcileJob(ctx.db, ctx.renderer, row) : row,
        ),
      );

      return synced.map((row) => serializeJob(row, ctx.renderer.backend));
    }),

  cancel: studioJobProcedure
    .input(z.object({ id: z.string().min(1).max(64) }))
    .mutation(async ({ ctx, input }) => {
      const [row] = await ctx.db
        .select()
        .from(animationJob)
        .where(and(eq(animationJob.id, input.id), eq(animationJob.userId, ctx.ownerId)))
        .limit(1);

      if (!row) {
        throw new TRPCError({ code: "NOT_FOUND", message: "Animation job not found." });
      }

      if (ctx.renderer.backend === "local") {
        try {
          await cancelRendererJob(ctx.renderer, row.id);
        } catch {
          // Still mark cancelled locally if renderer is unreachable.
        }
      }

      await ctx.db
        .update(animationJob)
        .set({ status: "cancelled", errorMessage: "Job cancelled by user." })
        .where(eq(animationJob.id, row.id));

      const [updated] = await ctx.db
        .select()
        .from(animationJob)
        .where(eq(animationJob.id, row.id))
        .limit(1);

      return serializeJob(updated ?? row, ctx.renderer.backend);
    }),

  delete: studioJobProcedure
    .input(z.object({ id: z.string().min(1).max(64) }))
    .mutation(async ({ ctx, input }) => {
      const [row] = await ctx.db
        .select()
        .from(animationJob)
        .where(and(eq(animationJob.id, input.id), eq(animationJob.userId, ctx.ownerId)))
        .limit(1);

      if (!row) {
        throw new TRPCError({ code: "NOT_FOUND", message: "Animation job not found." });
      }

      if (ctx.renderer.backend === "local") {
        await deleteRendererJob(ctx.renderer, row.id);
      }
      await ctx.db
        .delete(animationJob)
        .where(and(eq(animationJob.id, row.id), eq(animationJob.userId, ctx.ownerId)));

      return { deleted: true };
    }),
});
