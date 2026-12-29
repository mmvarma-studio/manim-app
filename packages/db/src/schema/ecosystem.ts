import { sql } from "drizzle-orm";
import { index, integer, real, sqliteTable, text } from "drizzle-orm/sqlite-core";

import { user } from "./auth";

export const projectFolder = sqliteTable(
  "project_folder",
  {
    id: text("id").primaryKey(),
    ownerId: text("owner_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    name: text("name").notNull(),
    color: text("color").notNull().default("#3B82F6"),
    parentId: text("parent_id"),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
  },
  (t) => [index("project_folder_owner_idx").on(t.ownerId)],
);

export const project = sqliteTable(
  "project",
  {
    id: text("id").primaryKey(),
    ownerId: text("owner_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    folderId: text("folder_id").references(() => projectFolder.id, { onDelete: "set null" }),
    title: text("title").notNull(),
    description: text("description").notNull().default(""),
    prompt: text("prompt").notNull().default(""),
    category: text("category").notNull().default("general"),
    tagsJson: text("tags_json").notNull().default("[]"),
    isFavorite: integer("is_favorite", { mode: "boolean" }).notNull().default(false),
    language: text("language").notNull().default("en"),
    style: text("style").notNull().default("educational_cartoon"),
    environment: text("environment").notNull().default("clean_math"),
    dslJson: text("dsl_json").notNull(),
    activeVersion: integer("active_version").notNull().default(1),
    isDeleted: integer("is_deleted", { mode: "boolean" }).notNull().default(false),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
    updatedAt: integer("updated_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .$onUpdate(() => new Date())
      .notNull(),
  },
  (t) => [
    index("project_owner_idx").on(t.ownerId),
    index("project_folder_idx").on(t.folderId),
    index("project_category_idx").on(t.category),
  ],
);

export const projectVersion = sqliteTable(
  "project_version",
  {
    id: text("id").primaryKey(),
    projectId: text("project_id")
      .notNull()
      .references(() => project.id, { onDelete: "cascade" }),
    versionNum: integer("version_num").notNull(),
    label: text("label").notNull().default("Autosave"),
    dslJson: text("dsl_json").notNull(),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
  },
  (t) => [index("project_version_project_idx").on(t.projectId)],
);

export const sceneRecord = sqliteTable(
  "scene_record",
  {
    id: text("id").primaryKey(),
    projectId: text("project_id")
      .notNull()
      .references(() => project.id, { onDelete: "cascade" }),
    sceneIndex: integer("scene_index").notNull(),
    title: text("title").notNull(),
    engine: text("engine").notNull().default("auto"),
    contentHash: text("content_hash").notNull().default(""),
    status: text("status").notNull().default("pending"),
    durationSec: real("duration_sec").notNull().default(3.0),
    cachedVideoKey: text("cached_video_key"),
    thumbnailKey: text("thumbnail_key"),
    lastErrorJson: text("last_error_json"),
    updatedAt: integer("updated_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .$onUpdate(() => new Date())
      .notNull(),
  },
  (t) => [index("scene_record_project_idx").on(t.projectId)],
);

export const characterPreset = sqliteTable(
  "character_preset",
  {
    id: text("id").primaryKey(),
    ownerId: text("owner_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    name: text("name").notNull(),
    description: text("description").notNull().default(""),
    rigJson: text("rig_json").notNull(),
    posesJson: text("poses_json").notNull().default("[]"),
    expressionsJson: text("expressions_json").notNull().default("[]"),
    isBuiltIn: integer("is_built_in", { mode: "boolean" }).notNull().default(false),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
    updatedAt: integer("updated_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .$onUpdate(() => new Date())
      .notNull(),
  },
  (t) => [index("character_preset_owner_idx").on(t.ownerId)],
);

export const mediaAsset = sqliteTable(
  "media_asset",
  {
    id: text("id").primaryKey(),
    ownerId: text("owner_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    kind: text("kind").notNull(), // video|scene|character|animation|image|audio|background|font|svg|project
    name: text("name").notNull(),
    mimeType: text("mime_type").notNull(),
    sizeBytes: integer("size_bytes").notNull().default(0),
    checksumSha256: text("checksum_sha256").notNull().default(""),
    storageKind: text("storage_kind").notNull().default("local"), // local|r2
    storageKey: text("storage_key").notNull(),
    tagsJson: text("tags_json").notNull().default("[]"),
    metadataJson: text("metadata_json").notNull().default("{}"),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
  },
  (t) => [
    index("media_asset_owner_idx").on(t.ownerId),
    index("media_asset_kind_idx").on(t.kind),
  ],
);

export const mediaCollection = sqliteTable("media_collection", {
  id: text("id").primaryKey(),
  ownerId: text("owner_id")
    .notNull()
    .references(() => user.id, { onDelete: "cascade" }),
  name: text("name").notNull(),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
    .notNull(),
});

export const mediaCollectionItem = sqliteTable(
  "media_collection_item",
  {
    id: text("id").primaryKey(),
    collectionId: text("collection_id")
      .notNull()
      .references(() => mediaCollection.id, { onDelete: "cascade" }),
    assetId: text("asset_id")
      .notNull()
      .references(() => mediaAsset.id, { onDelete: "cascade" }),
  },
  (t) => [index("media_collection_item_col_idx").on(t.collectionId)],
);

export const batchJob = sqliteTable(
  "batch_job",
  {
    id: text("id").primaryKey(),
    ownerId: text("owner_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    name: text("name").notNull(),
    presetJson: text("preset_json").notNull().default("{}"),
    namingTemplate: text("naming_template").notNull().default("{index}_{slug}"),
    concurrency: integer("concurrency").notNull().default(1),
    status: text("status").notNull().default("queued"), // queued|running|paused|completed|cancelled|failed
    totalItems: integer("total_items").notNull().default(0),
    completedItems: integer("completed_items").notNull().default(0),
    failedItems: integer("failed_items").notNull().default(0),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
    updatedAt: integer("updated_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .$onUpdate(() => new Date())
      .notNull(),
  },
  (t) => [index("batch_job_owner_idx").on(t.ownerId)],
);

/**
 * Durable DB-backed job queue replacing Cloudflare Queues dependency.
 * Non-Docker Linux worker daemons poll & atomically lease jobs from this table.
 */
export const renderQueueJob = sqliteTable(
  "render_queue_job",
  {
    id: text("id").primaryKey(),
    ownerId: text("owner_id")
      .notNull()
      .references(() => user.id, { onDelete: "cascade" }),
    projectId: text("project_id").references(() => project.id, { onDelete: "set null" }),
    batchId: text("batch_id").references(() => batchJob.id, { onDelete: "set null" }),
    jobKind: text("job_kind").notNull().default("render"), // render|scene|batch_item|export|tts
    priority: integer("priority").notNull().default(10),
    status: text("status").notNull().default("queued"), // queued|claimed|validating|rendering|composing|uploading|completed|failed|paused|cancelled
    progress: integer("progress").notNull().default(0),
    attempts: integer("attempts").notNull().default(0),
    maxAttempts: integer("max_attempts").notNull().default(3),
    workerId: text("worker_id"),
    leaseExpiresAt: integer("lease_expires_at"),
    heartbeatAt: integer("heartbeat_at"),
    cancelRequested: integer("cancel_requested", { mode: "boolean" }).notNull().default(false),
    outputName: text("output_name").notNull().default("render.mp4"),
    payloadJson: text("payload_json").notNull(),
    resultJson: text("result_json"),
    errorCode: text("error_code"),
    errorMessage: text("error_message"),
    peakRamMb: real("peak_ram_mb"),
    renderSpeedFps: real("render_speed_fps"),
    startedAt: integer("started_at", { mode: "timestamp_ms" }),
    completedAt: integer("completed_at", { mode: "timestamp_ms" }),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
    updatedAt: integer("updated_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .$onUpdate(() => new Date())
      .notNull(),
  },
  (t) => [
    index("render_queue_job_status_idx").on(t.status, t.priority),
    index("render_queue_job_batch_idx").on(t.batchId),
    index("render_queue_job_owner_idx").on(t.ownerId),
    index("render_queue_job_lease_idx").on(t.leaseExpiresAt),
  ],
);

export const pluginRecord = sqliteTable("plugin_record", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  version: text("version").notNull(),
  kind: text("kind").notNull(),
  manifestJson: text("manifest_json").notNull(),
  permissionsJson: text("permissions_json").notNull().default("[]"),
  sha256: text("sha256").notNull(),
  enabled: integer("enabled", { mode: "boolean" }).notNull().default(false),
  approvedAt: integer("approved_at", { mode: "timestamp_ms" }),
  lastError: text("last_error"),
  installedAt: integer("installed_at", { mode: "timestamp_ms" })
    .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
    .notNull(),
});

export const performanceSample = sqliteTable(
  "performance_sample",
  {
    id: text("id").primaryKey(),
    jobId: text("job_id"),
    backend: text("backend").notNull().default("local"),
    preset: text("preset").notNull().default("1080p30"),
    sceneCount: integer("scene_count").notNull().default(1),
    durationSec: real("duration_sec").notNull().default(0),
    renderTimeSec: real("render_time_sec").notNull().default(0),
    peakRamMb: real("peak_ram_mb").notNull().default(0),
    avgCpuPct: real("avg_cpu_pct").notNull().default(0),
    avgFps: real("avg_fps").notNull().default(0),
    createdAt: integer("created_at", { mode: "timestamp_ms" })
      .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
      .notNull(),
  },
  (t) => [index("performance_sample_created_idx").on(t.createdAt)],
);

export const workspaceLayout = sqliteTable("workspace_layout", {
  id: text("id").primaryKey(),
  ownerId: text("owner_id")
    .notNull()
    .references(() => user.id, { onDelete: "cascade" }),
  name: text("name").notNull(),
  layoutJson: text("layout_json").notNull(),
  isDefault: integer("is_default", { mode: "boolean" }).notNull().default(false),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" })
    .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
    .$onUpdate(() => new Date())
    .notNull(),
});

export const userPreference = sqliteTable("user_preference", {
  ownerId: text("owner_id")
    .primaryKey()
    .references(() => user.id, { onDelete: "cascade" }),
  uiLanguage: text("ui_language").notNull().default("en"),
  theme: text("theme").notNull().default("light"),
  workspaceMode: text("workspace_mode").notNull().default("beginner"), // beginner|advanced
  lowMemoryMode: integer("low_memory_mode", { mode: "boolean" }).notNull().default(true),
  preferredBackend: text("preferred_backend").notNull().default("local"),
  localLockHash: text("local_lock_hash"),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" })
    .default(sql`(cast(unixepoch('subsecond') * 1000 as integer))`)
    .$onUpdate(() => new Date())
    .notNull(),
});
