import { ensureGuestStudioUser } from "@manim-app/auth/site-access";
import {
  batchJob,
  characterPreset,
  mediaAsset,
  mediaCollection,
  performanceSample,
  pluginRecord,
  project,
  projectFolder,
  projectVersion,
  renderQueueJob,
  userPreference,
  workspaceLayout,
} from "@manim-app/db/schema/ecosystem";
import {
  CONCEPT_CATALOG,
  ENVIRONMENT_CATALOG,
  KNOWLEDGE_MANIFEST,
  OBJECT_CATALOG,
  SCENE_TEMPLATES,
} from "@manim-app/knowledge-library";
import { SceneDslV2Schema, StickmanRigSchema } from "@manim-app/scene-engine";
import { TRPCError } from "@trpc/server";
import { and, desc, eq, isNull } from "drizzle-orm";
import { z } from "zod";

import { publicProcedure, router } from "../index";

const studioProcedure = publicProcedure.use(async ({ ctx, next }) => {
  const ownerId = ctx.session?.user.id ?? (await ensureGuestStudioUser(ctx.db));
  return next({ ctx: { ...ctx, ownerId } });
});

function genId(prefix: string): string {
  return `${prefix}_${crypto.randomUUID().replace(/-/g, "").slice(0, 16)}`;
}

function rendererHeaders(apiKey?: string): Record<string, string> {
  const h: Record<string, string> = { "Content-Type": "application/json" };
  if (apiKey?.trim()) {
    h["X-Renderer-Api-Key"] = apiKey.trim();
    h["X-Manim-Api-Key"] = apiKey.trim();
  }
  return h;
}

async function callRendererV2<T>(
  baseUrl: string,
  apiKey: string | undefined,
  path: string,
  init?: RequestInit,
): Promise<T | null> {
  const cleanBase = baseUrl.replace(/\/+$/, "");
  try {
    const res = await fetch(`${cleanBase}${path}`, {
      ...init,
      headers: {
        ...rendererHeaders(apiKey),
        ...(init?.headers as Record<string, string> | undefined),
      },
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export const projectsRouter = router({
  listFolders: studioProcedure.query(async ({ ctx }) => {
    return ctx.db
      .select()
      .from(projectFolder)
      .where(eq(projectFolder.ownerId, ctx.ownerId))
      .orderBy(desc(projectFolder.createdAt));
  }),

  createFolder: studioProcedure
    .input(z.object({ name: z.string().min(1).max(80), color: z.string().default("#3B82F6") }))
    .mutation(async ({ ctx, input }) => {
      const id = genId("fld");
      await ctx.db.insert(projectFolder).values({
        id,
        ownerId: ctx.ownerId,
        name: input.name.trim(),
        color: input.color,
      });
      return { id, name: input.name.trim(), color: input.color };
    }),

  list: studioProcedure
    .input(
      z
        .object({
          search: z.string().optional(),
          category: z.string().optional(),
          folderId: z.string().optional(),
          favoritesOnly: z.boolean().optional(),
          includeDeleted: z.boolean().optional(),
        })
        .optional(),
    )
    .query(async ({ ctx, input }) => {
      const rows = await ctx.db
        .select()
        .from(project)
        .where(eq(project.ownerId, ctx.ownerId))
        .orderBy(desc(project.updatedAt));
      return rows.filter((r) => {
        if (!input?.includeDeleted && r.isDeleted) return false;
        if (input?.favoritesOnly && !r.isFavorite) return false;
        if (input?.category && r.category !== input.category) return false;
        if (input?.folderId && r.folderId !== input.folderId) return false;
        if (input?.search) {
          const q = input.search.toLowerCase();
          return r.title.toLowerCase().includes(q) || r.prompt.toLowerCase().includes(q);
        }
        return true;
      });
    }),

  get: studioProcedure.input(z.object({ id: z.string() })).query(async ({ ctx, input }) => {
    const [row] = await ctx.db
      .select()
      .from(project)
      .where(and(eq(project.id, input.id), eq(project.ownerId, ctx.ownerId)))
      .limit(1);
    if (!row) throw new TRPCError({ code: "NOT_FOUND", message: "Project not found." });
    const versions = await ctx.db
      .select({
        id: projectVersion.id,
        versionNum: projectVersion.versionNum,
        label: projectVersion.label,
        createdAt: projectVersion.createdAt,
      })
      .from(projectVersion)
      .where(eq(projectVersion.projectId, row.id))
      .orderBy(desc(projectVersion.versionNum));
    return { ...row, versions };
  }),

  create: studioProcedure
    .input(
      z.object({
        title: z.string().min(1).max(200),
        description: z.string().max(600).default(""),
        prompt: z.string().max(4000).default(""),
        category: z.string().default("general"),
        folderId: z.string().nullable().optional(),
        language: z.enum(["en", "te", "hi"]).default("en"),
        style: z.string().default("educational_cartoon"),
        environment: z.string().default("clean_math"),
        dsl: SceneDslV2Schema,
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const id = genId("prj");
      const dslJson = JSON.stringify(input.dsl);
      await ctx.db.insert(project).values({
        id,
        ownerId: ctx.ownerId,
        folderId: input.folderId ?? null,
        title: input.title,
        description: input.description,
        prompt: input.prompt,
        category: input.category,
        language: input.language,
        style: input.style,
        environment: input.environment,
        dslJson,
        activeVersion: 1,
      });
      await ctx.db.insert(projectVersion).values({
        id: genId("ver"),
        projectId: id,
        versionNum: 1,
        label: "Initial version",
        dslJson,
      });
      return { id, activeVersion: 1 };
    }),

  autosave: studioProcedure
    .input(
      z.object({
        id: z.string(),
        title: z.string().min(1).max(200).optional(),
        dsl: SceneDslV2Schema,
        snapshotLabel: z.string().max(80).optional(),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const [row] = await ctx.db
        .select()
        .from(project)
        .where(and(eq(project.id, input.id), eq(project.ownerId, ctx.ownerId)))
        .limit(1);
      if (!row) throw new TRPCError({ code: "NOT_FOUND" });
      const dslJson = JSON.stringify(input.dsl);
      const nextVer = input.snapshotLabel ? row.activeVersion + 1 : row.activeVersion;
      await ctx.db
        .update(project)
        .set({
          ...(input.title ? { title: input.title } : {}),
          dslJson,
          activeVersion: nextVer,
        })
        .where(eq(project.id, row.id));
      if (input.snapshotLabel) {
        await ctx.db.insert(projectVersion).values({
          id: genId("ver"),
          projectId: row.id,
          versionNum: nextVer,
          label: input.snapshotLabel,
          dslJson,
        });
      }
      return { id: row.id, activeVersion: nextVer };
    }),

  toggleFavorite: studioProcedure
    .input(z.object({ id: z.string(), isFavorite: z.boolean() }))
    .mutation(async ({ ctx, input }) => {
      await ctx.db
        .update(project)
        .set({ isFavorite: input.isFavorite })
        .where(and(eq(project.id, input.id), eq(project.ownerId, ctx.ownerId)));
      return { ok: true };
    }),

  duplicate: studioProcedure.input(z.object({ id: z.string() })).mutation(async ({ ctx, input }) => {
    const [src] = await ctx.db
      .select()
      .from(project)
      .where(and(eq(project.id, input.id), eq(project.ownerId, ctx.ownerId)))
      .limit(1);
    if (!src) throw new TRPCError({ code: "NOT_FOUND" });
    const newId = genId("prj");
    await ctx.db.insert(project).values({
      id: newId,
      ownerId: ctx.ownerId,
      folderId: src.folderId,
      title: `${src.title} (Copy)`,
      description: src.description,
      prompt: src.prompt,
      category: src.category,
      tagsJson: src.tagsJson,
      language: src.language,
      style: src.style,
      environment: src.environment,
      dslJson: src.dslJson,
      activeVersion: 1,
    });
    return { id: newId };
  }),

  restoreVersion: studioProcedure
    .input(z.object({ projectId: z.string(), versionId: z.string() }))
    .mutation(async ({ ctx, input }) => {
      const [ver] = await ctx.db
        .select()
        .from(projectVersion)
        .where(and(eq(projectVersion.id, input.versionId), eq(projectVersion.projectId, input.projectId)))
        .limit(1);
      if (!ver) throw new TRPCError({ code: "NOT_FOUND" });
      await ctx.db
        .update(project)
        .set({ dslJson: ver.dslJson, activeVersion: ver.versionNum })
        .where(and(eq(project.id, input.projectId), eq(project.ownerId, ctx.ownerId)));
      return { ok: true, dslJson: ver.dslJson };
    }),

  softDelete: studioProcedure
    .input(z.object({ id: z.string(), deleted: z.boolean().default(true) }))
    .mutation(async ({ ctx, input }) => {
      await ctx.db
        .update(project)
        .set({ isDeleted: input.deleted })
        .where(and(eq(project.id, input.id), eq(project.ownerId, ctx.ownerId)));
      return { ok: true };
    }),
});

export const plannerRouter = router({
  knowledge: publicProcedure.query(() => ({
    manifest: KNOWLEDGE_MANIFEST,
    concepts: CONCEPT_CATALOG,
    objects: OBJECT_CATALOG,
    environments: ENVIRONMENT_CATALOG,
    templates: SCENE_TEMPLATES,
  })),

  planV2: studioProcedure
    .input(
      z.object({
        prompt: z.string().min(1).max(4000),
        language: z.enum(["en", "te", "hi"]).optional(),
        styleOverride: z.string().optional(),
        environmentOverride: z.string().optional(),
        engineOverride: z.enum(["auto", "manim", "svg", "html_css_js"]).optional(),
        manualObjectOverrides: z.record(z.string(), z.string()).optional(),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const remote = await callRendererV2<{
        dsl: unknown;
        manimCode: string;
        validation: unknown;
      }>(ctx.renderer.baseUrl, ctx.renderer.apiKey, "/api/v2/plan", {
        method: "POST",
        body: JSON.stringify(input),
      });
      if (remote) {
        return { ...remote, source: "renderer_v2" as const };
      }
      throw new TRPCError({
        code: "PRECONDITION_FAILED",
        message: "Renderer v2 planner is offline. Start the local renderer service on port 8000.",
      });
    }),

  validateV2: studioProcedure
    .input(z.object({ dsl: SceneDslV2Schema }))
    .mutation(async ({ ctx, input }) => {
      const remote = await callRendererV2<{ validation: unknown; manimCode: string }>(
        ctx.renderer.baseUrl,
        ctx.renderer.apiKey,
        "/api/v2/validate",
        {
          method: "POST",
          body: JSON.stringify(input.dsl),
        },
      );
      if (!remote) {
        throw new TRPCError({ code: "PRECONDITION_FAILED", message: "Renderer offline." });
      }
      return remote;
    }),

  enqueueRenderV2: studioProcedure
    .input(
      z.object({
        projectId: z.string().optional(),
        dsl: SceneDslV2Schema,
        outputName: z.string().max(120).default("render.mp4"),
        synthesizeTts: z.boolean().default(false),
        ttsVoiceId: z.string().optional(),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const id = genId("jobv2");
      await ctx.db.insert(renderQueueJob).values({
        id,
        ownerId: ctx.ownerId,
        projectId: input.projectId ?? null,
        jobKind: "render",
        status: "queued",
        progress: 5,
        outputName: input.outputName,
        payloadJson: JSON.stringify({
          dsl: input.dsl,
          synthesizeTts: input.synthesizeTts,
          ttsVoiceId: input.ttsVoiceId,
        }),
      });

      // When running local backend directly, also trigger /api/v2/render immediately
      if (ctx.renderer.backend === "local") {
        const res = await callRendererV2<{ jobId: string; status: string }>(
          ctx.renderer.baseUrl,
          ctx.renderer.apiKey,
          "/api/v2/render",
          {
            method: "POST",
            body: JSON.stringify({
              jobId: id,
              dsl: input.dsl,
              synthesizeTts: input.synthesizeTts,
              ttsVoiceId: input.ttsVoiceId,
            }),
          },
        );
        if (res) {
          await ctx.db
            .update(renderQueueJob)
            .set({ status: "rendering", progress: 20 })
            .where(eq(renderQueueJob.id, id));
        }
      }
      return { id, status: "queued" };
    }),

  queueJobStatus: studioProcedure.input(z.object({ id: z.string() })).query(async ({ ctx, input }) => {
    const [row] = await ctx.db
      .select()
      .from(renderQueueJob)
      .where(and(eq(renderQueueJob.id, input.id), eq(renderQueueJob.ownerId, ctx.ownerId)))
      .limit(1);
    if (!row) throw new TRPCError({ code: "NOT_FOUND" });

    if (ctx.renderer.backend === "local" && !["completed", "failed", "cancelled"].includes(row.status)) {
      const remote = await callRendererV2<{
        status: string;
        progress: number;
        error?: string;
        videoUrl?: string;
        thumbnailUrl?: string;
        subtitlesUrl?: string;
        durationSec?: number;
        sizeBytes?: number;
      }>(ctx.renderer.baseUrl, ctx.renderer.apiKey, `/api/v2/jobs/${row.id}`);
      if (remote) {
        const nextStatus = remote.status;
        await ctx.db
          .update(renderQueueJob)
          .set({
            status: nextStatus,
            progress: remote.progress ?? row.progress,
            errorMessage: remote.error ?? null,
            resultJson: remote.videoUrl ? JSON.stringify(remote) : row.resultJson,
            completedAt: nextStatus === "completed" ? new Date() : row.completedAt,
          })
          .where(eq(renderQueueJob.id, row.id));
        return { ...row, status: nextStatus, progress: remote.progress, remote };
      }
    }
    return {
      ...row,
      remote: row.resultJson ? (JSON.parse(row.resultJson) as Record<string, unknown>) : null,
    };
  }),
});

export const charactersRouter = router({
  list: studioProcedure.query(async ({ ctx }) => {
    return ctx.db
      .select()
      .from(characterPreset)
      .where(eq(characterPreset.ownerId, ctx.ownerId))
      .orderBy(desc(characterPreset.updatedAt));
  }),

  save: studioProcedure
    .input(
      z.object({
        id: z.string().optional(),
        name: z.string().min(1).max(80),
        description: z.string().max(300).default(""),
        rig: StickmanRigSchema,
        poses: z.array(z.record(z.string(), z.unknown())).default([]),
        expressions: z.array(z.string()).default(["neutral", "happy", "curious", "speaking"]),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const id = input.id ?? genId("chr");
      await ctx.db
        .insert(characterPreset)
        .values({
          id,
          ownerId: ctx.ownerId,
          name: input.name,
          description: input.description,
          rigJson: JSON.stringify(input.rig),
          posesJson: JSON.stringify(input.poses),
          expressionsJson: JSON.stringify(input.expressions),
        })
        .onConflictDoUpdate({
          target: characterPreset.id,
          set: {
            name: input.name,
            description: input.description,
            rigJson: JSON.stringify(input.rig),
            posesJson: JSON.stringify(input.poses),
            expressionsJson: JSON.stringify(input.expressions),
          },
        });
      return { id };
    }),

  delete: studioProcedure.input(z.object({ id: z.string() })).mutation(async ({ ctx, input }) => {
    await ctx.db
      .delete(characterPreset)
      .where(and(eq(characterPreset.id, input.id), eq(characterPreset.ownerId, ctx.ownerId)));
    return { ok: true };
  }),
});

export const mediaRouter = router({
  list: studioProcedure
    .input(z.object({ kind: z.string().optional(), search: z.string().optional() }).optional())
    .query(async ({ ctx, input }) => {
      const rows = await ctx.db
        .select()
        .from(mediaAsset)
        .where(eq(mediaAsset.ownerId, ctx.ownerId))
        .orderBy(desc(mediaAsset.createdAt));
      return rows.filter((r) => {
        if (input?.kind && r.kind !== input.kind) return false;
        if (input?.search && !r.name.toLowerCase().includes(input.search.toLowerCase())) return false;
        return true;
      });
    }),

  register: studioProcedure
    .input(
      z.object({
        kind: z.string(),
        name: z.string().min(1).max(160),
        mimeType: z.string(),
        sizeBytes: z.number().int().nonnegative().default(0),
        storageKey: z.string(),
        tags: z.array(z.string()).default([]),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const id = genId("med");
      await ctx.db.insert(mediaAsset).values({
        id,
        ownerId: ctx.ownerId,
        kind: input.kind,
        name: input.name,
        mimeType: input.mimeType,
        sizeBytes: input.sizeBytes,
        storageKey: input.storageKey,
        tagsJson: JSON.stringify(input.tags),
      });
      return { id };
    }),

  listCollections: studioProcedure.query(async ({ ctx }) => {
    return ctx.db.select().from(mediaCollection).where(eq(mediaCollection.ownerId, ctx.ownerId));
  }),
});

export const audioRouter = router({
  bundledCatalog: studioProcedure.query(async ({ ctx }) => {
    const remote = await callRendererV2<{ assets: Array<Record<string, unknown>> }>(
      ctx.renderer.baseUrl,
      ctx.renderer.apiKey,
      "/api/v2/audio/bundled",
    );
    return remote?.assets ?? [];
  }),

  ttsVoices: studioProcedure.query(async ({ ctx }) => {
    const remote = await callRendererV2<{ voices: Array<{ id: string; name: string; language: string; provider: string }> }>(
      ctx.renderer.baseUrl,
      ctx.renderer.apiKey,
      "/api/v2/tts/voices",
    );
    return remote?.voices ?? [];
  }),

  synthesize: studioProcedure
    .input(
      z.object({
        text: z.string().min(1).max(1500),
        language: z.enum(["en", "te", "hi"]).default("en"),
        voiceId: z.string().optional(),
        rate: z.number().int().min(-5).max(5).default(0),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const remote = await callRendererV2<Record<string, unknown>>(
        ctx.renderer.baseUrl,
        ctx.renderer.apiKey,
        "/api/v2/tts/synthesize",
        { method: "POST", body: JSON.stringify(input) },
      );
      if (!remote) {
        throw new TRPCError({ code: "PRECONDITION_FAILED", message: "Offline TTS service unreachable." });
      }
      return remote;
    }),
});

export const batchRouter = router({
  list: studioProcedure.query(async ({ ctx }) => {
    const batches = await ctx.db
      .select()
      .from(batchJob)
      .where(eq(batchJob.ownerId, ctx.ownerId))
      .orderBy(desc(batchJob.createdAt));
    const jobs = await ctx.db
      .select()
      .from(renderQueueJob)
      .where(eq(renderQueueJob.ownerId, ctx.ownerId))
      .orderBy(desc(renderQueueJob.createdAt))
      .limit(100);
    return { batches, jobs };
  }),

  create: studioProcedure
    .input(
      z.object({
        name: z.string().min(1).max(120),
        prompts: z.array(z.string().min(1).max(4000)).min(1).max(50),
        preset: z.enum(["480p15", "720p30", "1080p30"]).default("1080p30"),
        concurrency: z.number().int().min(1).max(4).default(1),
        namingTemplate: z.string().default("{index}_{slug}"),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const batchId = genId("bat");
      await ctx.db.insert(batchJob).values({
        id: batchId,
        ownerId: ctx.ownerId,
        name: input.name,
        presetJson: JSON.stringify({ preset: input.preset }),
        namingTemplate: input.namingTemplate,
        concurrency: input.concurrency,
        status: "queued",
        totalItems: input.prompts.length,
      });

      const createdIds: string[] = [];
      for (let i = 0; i < input.prompts.length; i += 1) {
        const promptText = input.prompts[i]!;
        const slug = promptText
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, "_")
          .replace(/^_|_$/g, "")
          .slice(0, 32);
        const outputName = `${input.namingTemplate
          .replace("{index}", String(i + 1).padStart(2, "0"))
          .replace("{slug}", slug || "video")}.mp4`;
        const jid = genId("bq");
        await ctx.db.insert(renderQueueJob).values({
          id: jid,
          ownerId: ctx.ownerId,
          batchId,
          jobKind: "batch_item",
          status: "queued",
          outputName,
          payloadJson: JSON.stringify({ prompt: promptText, preset: input.preset }),
        });
        createdIds.push(jid);
      }
      return { batchId, jobIds: createdIds };
    }),

  updateBatchStatus: studioProcedure
    .input(z.object({ batchId: z.string(), status: z.enum(["queued", "paused", "cancelled"]) }))
    .mutation(async ({ ctx, input }) => {
      await ctx.db
        .update(batchJob)
        .set({ status: input.status })
        .where(and(eq(batchJob.id, input.batchId), eq(batchJob.ownerId, ctx.ownerId)));
      if (input.status === "cancelled") {
        await ctx.db
          .update(renderQueueJob)
          .set({ cancelRequested: true, status: "cancelled" })
          .where(and(eq(renderQueueJob.batchId, input.batchId), eq(renderQueueJob.ownerId, ctx.ownerId)));
      } else if (input.status === "paused") {
        await ctx.db
          .update(renderQueueJob)
          .set({ status: "paused" })
          .where(
            and(
              eq(renderQueueJob.batchId, input.batchId),
              eq(renderQueueJob.status, "queued"),
              eq(renderQueueJob.ownerId, ctx.ownerId),
            ),
          );
      } else {
        await ctx.db
          .update(renderQueueJob)
          .set({ status: "queued" })
          .where(
            and(
              eq(renderQueueJob.batchId, input.batchId),
              eq(renderQueueJob.status, "paused"),
              eq(renderQueueJob.ownerId, ctx.ownerId),
            ),
          );
      }
      return { ok: true };
    }),

  retryJob: studioProcedure.input(z.object({ jobId: z.string() })).mutation(async ({ ctx, input }) => {
    await ctx.db
      .update(renderQueueJob)
      .set({ status: "queued", errorCode: null, errorMessage: null, cancelRequested: false, progress: 0 })
      .where(and(eq(renderQueueJob.id, input.jobId), eq(renderQueueJob.ownerId, ctx.ownerId)));
    return { ok: true };
  }),
});

export const pluginsRouter = router({
  list: studioProcedure.query(async ({ ctx }) => {
    const installed = await ctx.db.select().from(pluginRecord);
    const runtime = await callRendererV2<{ customPythonAllowed: boolean }>(
      ctx.renderer.baseUrl,
      ctx.renderer.apiKey,
      "/api/v2/plugins",
    );
    return {
      installed,
      customPythonAllowed: runtime?.customPythonAllowed ?? false,
    };
  }),

  validateAndInstall: studioProcedure
    .input(
      z.object({
        manifest: z.record(z.string(), z.unknown()),
        pythonSource: z.string().optional(),
        explicitApproval: z.boolean().default(false),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const check = await callRendererV2<{
        valid: boolean;
        sha256: string;
        errors: string[];
        warnings: string[];
        requires_python_approval: boolean;
      }>(ctx.renderer.baseUrl, ctx.renderer.apiKey, "/api/v2/plugins/validate", {
        method: "POST",
        body: JSON.stringify({ manifest: input.manifest, pythonSource: input.pythonSource }),
      });
      if (!check) {
        throw new TRPCError({ code: "PRECONDITION_FAILED", message: "Plugin validator offline." });
      }
      if (!check.valid) {
        return { ok: false, errors: check.errors, warnings: check.warnings, sha256: check.sha256 };
      }
      if (check.requires_python_approval && !input.explicitApproval) {
        return {
          ok: false,
          requiresApproval: true,
          errors: [],
          warnings: check.warnings,
          sha256: check.sha256,
        };
      }
      const id = String(input.manifest.id);
      await ctx.db
        .insert(pluginRecord)
        .values({
          id,
          name: String(input.manifest.name),
          version: String(input.manifest.version),
          kind: String(input.manifest.type),
          manifestJson: JSON.stringify(input.manifest),
          permissionsJson: JSON.stringify(input.manifest.permissions ?? []),
          sha256: check.sha256,
          enabled: true,
          approvedAt: input.explicitApproval ? new Date() : null,
        })
        .onConflictDoUpdate({
          target: pluginRecord.id,
          set: {
            version: String(input.manifest.version),
            manifestJson: JSON.stringify(input.manifest),
            sha256: check.sha256,
            enabled: true,
          },
        });
      return { ok: true, id, sha256: check.sha256, warnings: check.warnings };
    }),

  toggle: studioProcedure
    .input(z.object({ id: z.string(), enabled: z.boolean() }))
    .mutation(async ({ ctx, input }) => {
      await ctx.db.update(pluginRecord).set({ enabled: input.enabled }).where(eq(pluginRecord.id, input.id));
      return { ok: true };
    }),

  remove: studioProcedure.input(z.object({ id: z.string() })).mutation(async ({ ctx, input }) => {
    await ctx.db.delete(pluginRecord).where(eq(pluginRecord.id, input.id));
    return { ok: true };
  }),

  inspectPython: studioProcedure
    .input(z.object({ source: z.string().min(1).max(60000) }))
    .mutation(async ({ ctx, input }) => {
      const res = await callRendererV2<Record<string, unknown>>(
        ctx.renderer.baseUrl,
        ctx.renderer.apiKey,
        "/api/v2/python/inspect",
        { method: "POST", body: JSON.stringify(input) },
      );
      if (!res) throw new TRPCError({ code: "PRECONDITION_FAILED", message: "Renderer offline." });
      return res;
    }),
});

export const telemetryRouter = router({
  metrics: studioProcedure.query(async ({ ctx }) => {
    const [system, deps, samples, activeJobs] = await Promise.all([
      callRendererV2<Record<string, unknown>>(ctx.renderer.baseUrl, ctx.renderer.apiKey, "/api/v2/system/metrics"),
      callRendererV2<Record<string, unknown>>(ctx.renderer.baseUrl, ctx.renderer.apiKey, "/api/v2/system/dependencies"),
      ctx.db.select().from(performanceSample).orderBy(desc(performanceSample.createdAt)).limit(25),
      ctx.db.select().from(renderQueueJob).where(isNull(renderQueueJob.completedAt)).limit(25),
    ]);
    return { system, deps, samples, activeQueueCount: activeJobs.length };
  }),
});

export const settingsRouter = router({
  getPreferences: studioProcedure.query(async ({ ctx }) => {
    const [pref] = await ctx.db
      .select()
      .from(userPreference)
      .where(eq(userPreference.ownerId, ctx.ownerId))
      .limit(1);
    const layouts = await ctx.db
      .select()
      .from(workspaceLayout)
      .where(eq(workspaceLayout.ownerId, ctx.ownerId));
    return {
      preferences: pref ?? {
        ownerId: ctx.ownerId,
        uiLanguage: "en",
        theme: "light",
        workspaceMode: "beginner",
        lowMemoryMode: true,
        preferredBackend: ctx.renderer.backend,
      },
      layouts,
    };
  }),

  updatePreferences: studioProcedure
    .input(
      z.object({
        uiLanguage: z.enum(["en", "te", "hi"]).optional(),
        theme: z.enum(["light", "dark", "studio"]).optional(),
        workspaceMode: z.enum(["beginner", "advanced"]).optional(),
        lowMemoryMode: z.boolean().optional(),
        preferredBackend: z.enum(["local", "db_worker"]).optional(),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      await ctx.db
        .insert(userPreference)
        .values({ ownerId: ctx.ownerId, ...input })
        .onConflictDoUpdate({
          target: userPreference.ownerId,
          set: input,
        });
      return { ok: true };
    }),

  saveLayout: studioProcedure
    .input(z.object({ name: z.string().min(1).max(60), layoutJson: z.string().min(2) }))
    .mutation(async ({ ctx, input }) => {
      const id = genId("lay");
      await ctx.db.insert(workspaceLayout).values({
        id,
        ownerId: ctx.ownerId,
        name: input.name,
        layoutJson: input.layoutJson,
      });
      return { id };
    }),
});
