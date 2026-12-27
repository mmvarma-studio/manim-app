import { defineRelationsPart, sql } from "drizzle-orm";
import { index, integer, real, sqliteTable, text } from "drizzle-orm/sqlite-core";

import { user } from "./auth";

export const animationJob = sqliteTable(
  "animation_job",
  {
    id: text("id").primaryKey(),
    userId: text("user_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    prompt: text("prompt").notNull(),
    category: text("category").notNull(),
    preset: text("preset").notNull().default("480p15"),
    status: text("status").notNull().default("queued"),
    progress: integer("progress").notNull().default(0),
    title: text("title").notNull(),
    summary: text("summary").notNull().default(""),
    sceneIrJson: text("scene_ir_json").notNull(),
    warningsJson: text("warnings_json").notNull().default("[]"),
    errorMessage: text("error_message"),
    durationSec: real("duration_sec"),
    width: integer("width").notNull().default(854),
    height: integer("height").notNull().default(480),
    fps: integer("fps").notNull().default(15),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
    updatedAt: integer("updated_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .$onUpdate(() => /* @__PURE__ */ new Date())
      .notNull(),
    completedAt: integer("completed_at", { mode: "timestamp_ms" }),
  },
  (table) => [
    index("animation_job_userId_idx").on(table.userId),
    index("animation_job_status_idx").on(table.status),
  ],
);

export const videoAsset = sqliteTable(
  "video_asset",
  {
    id: text("id").primaryKey(),
    jobId: text("job_id")
      .notNull()
      .unique()
      .references(() => animationJob.id, { onDelete: "cascade" }),
    userId: text("user_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    storageKind: text("storage_kind").notNull().default("local"),
    storageKey: text("storage_key").notNull(),
    mimeType: text("mime_type").notNull().default("video/mp4"),
    sizeBytes: integer("size_bytes").notNull().default(0),
    durationSec: real("duration_sec").notNull().default(0),
    width: integer("width").notNull().default(854),
    height: integer("height").notNull().default(480),
    fps: integer("fps").notNull().default(15),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
  },
  (table) => [index("video_asset_userId_idx").on(table.userId)],
);

export const jobRelations = defineRelationsPart({ user, animationJob, videoAsset }, (r) => ({
  animationJob: {
    user: r.one.user({
      from: r.animationJob.userId,
      to: r.user.id,
    }),
    videoAsset: r.one.videoAsset({
      from: r.animationJob.id,
      to: r.videoAsset.jobId,
    }),
  },
  videoAsset: {
    job: r.one.animationJob({
      from: r.videoAsset.jobId,
      to: r.animationJob.id,
    }),
    user: r.one.user({
      from: r.videoAsset.userId,
      to: r.user.id,
    }),
  },
}));
