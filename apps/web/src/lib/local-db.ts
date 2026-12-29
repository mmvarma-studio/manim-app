import { createClient } from "@libsql/client";
import type { Database } from "@manim-app/db";
import { relations } from "@manim-app/db/relations";
import { drizzle } from "drizzle-orm/libsql";

const INIT_STATEMENTS = [
  `CREATE TABLE IF NOT EXISTS user (
    id text PRIMARY KEY,
    name text NOT NULL,
    email text NOT NULL UNIQUE,
    email_verified integer DEFAULT 0 NOT NULL,
    image text,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS session (
    id text PRIMARY KEY,
    expires_at integer NOT NULL,
    token text NOT NULL UNIQUE,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    ip_address text,
    user_agent text,
    user_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE
  )`,
  `CREATE TABLE IF NOT EXISTS account (
    id text PRIMARY KEY,
    account_id text NOT NULL,
    provider_id text NOT NULL,
    user_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    access_token text,
    refresh_token text,
    id_token text,
    access_token_expires_at integer,
    refresh_token_expires_at integer,
    scope text,
    password text,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS verification (
    id text PRIMARY KEY,
    identifier text NOT NULL,
    value text NOT NULL,
    expires_at integer NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS animation_job (
    id text PRIMARY KEY,
    user_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    prompt text NOT NULL,
    category text NOT NULL,
    preset text DEFAULT '480p15' NOT NULL,
    status text DEFAULT 'queued' NOT NULL,
    progress integer DEFAULT 0 NOT NULL,
    title text NOT NULL,
    summary text DEFAULT '' NOT NULL,
    scene_ir_json text NOT NULL,
    warnings_json text DEFAULT '[]' NOT NULL,
    error_message text,
    duration_sec real,
    width integer DEFAULT 854 NOT NULL,
    height integer DEFAULT 480 NOT NULL,
    fps integer DEFAULT 15 NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    completed_at integer
  )`,
  `CREATE TABLE IF NOT EXISTS video_asset (
    id text PRIMARY KEY,
    job_id text NOT NULL UNIQUE REFERENCES animation_job(id) ON DELETE CASCADE,
    user_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    storage_kind text DEFAULT 'local' NOT NULL,
    storage_key text NOT NULL,
    mime_type text DEFAULT 'video/mp4' NOT NULL,
    size_bytes integer DEFAULT 0 NOT NULL,
    duration_sec real DEFAULT 0 NOT NULL,
    width integer DEFAULT 854 NOT NULL,
    height integer DEFAULT 480 NOT NULL,
    fps integer DEFAULT 15 NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS site_access_config (
    id text PRIMARY KEY,
    password_hash text NOT NULL,
    password_version integer DEFAULT 1 NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_by_email text
  )`,
  `CREATE TABLE IF NOT EXISTS site_access_session (
    id text PRIMARY KEY,
    token_hash text NOT NULL UNIQUE,
    password_version integer NOT NULL,
    ip_hash text,
    user_agent text,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    expires_at integer NOT NULL,
    revoked_at integer
  )`,
  `CREATE TABLE IF NOT EXISTS site_access_attempt (
    ip_hash text PRIMARY KEY,
    failed_count integer DEFAULT 0 NOT NULL,
    window_started_at integer NOT NULL,
    locked_until integer,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS renderer_config (
    id text PRIMARY KEY,
    url text NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS project_folder (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name text NOT NULL,
    color text DEFAULT '#3B82F6' NOT NULL,
    parent_id text,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS project (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    folder_id text REFERENCES project_folder(id) ON DELETE SET NULL,
    title text NOT NULL,
    description text DEFAULT '' NOT NULL,
    prompt text DEFAULT '' NOT NULL,
    category text DEFAULT 'general' NOT NULL,
    tags_json text DEFAULT '[]' NOT NULL,
    is_favorite integer DEFAULT 0 NOT NULL,
    language text DEFAULT 'en' NOT NULL,
    style text DEFAULT 'educational_cartoon' NOT NULL,
    environment text DEFAULT 'clean_math' NOT NULL,
    dsl_json text NOT NULL,
    active_version integer DEFAULT 1 NOT NULL,
    is_deleted integer DEFAULT 0 NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS project_version (
    id text PRIMARY KEY,
    project_id text NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    version_num integer NOT NULL,
    label text DEFAULT 'Autosave' NOT NULL,
    dsl_json text NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS scene_record (
    id text PRIMARY KEY,
    project_id text NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    scene_index integer NOT NULL,
    title text NOT NULL,
    engine text DEFAULT 'auto' NOT NULL,
    content_hash text DEFAULT '' NOT NULL,
    status text DEFAULT 'pending' NOT NULL,
    duration_sec real DEFAULT 3.0 NOT NULL,
    cached_video_key text,
    thumbnail_key text,
    last_error_json text,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS character_preset (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name text NOT NULL,
    description text DEFAULT '' NOT NULL,
    rig_json text NOT NULL,
    poses_json text DEFAULT '[]' NOT NULL,
    expressions_json text DEFAULT '[]' NOT NULL,
    is_built_in integer DEFAULT 0 NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS media_asset (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    kind text NOT NULL,
    name text NOT NULL,
    mime_type text NOT NULL,
    size_bytes integer DEFAULT 0 NOT NULL,
    checksum_sha256 text DEFAULT '' NOT NULL,
    storage_kind text DEFAULT 'local' NOT NULL,
    storage_key text NOT NULL,
    tags_json text DEFAULT '[]' NOT NULL,
    metadata_json text DEFAULT '{}' NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS media_collection (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name text NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS media_collection_item (
    id text PRIMARY KEY,
    collection_id text NOT NULL REFERENCES media_collection(id) ON DELETE CASCADE,
    asset_id text NOT NULL REFERENCES media_asset(id) ON DELETE CASCADE
  )`,
  `CREATE TABLE IF NOT EXISTS batch_job (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name text NOT NULL,
    preset_json text DEFAULT '{}' NOT NULL,
    naming_template text DEFAULT '{index}_{slug}' NOT NULL,
    concurrency integer DEFAULT 1 NOT NULL,
    status text DEFAULT 'queued' NOT NULL,
    total_items integer DEFAULT 0 NOT NULL,
    completed_items integer DEFAULT 0 NOT NULL,
    failed_items integer DEFAULT 0 NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS render_queue_job (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    project_id text REFERENCES project(id) ON DELETE SET NULL,
    batch_id text REFERENCES batch_job(id) ON DELETE SET NULL,
    job_kind text DEFAULT 'render' NOT NULL,
    priority integer DEFAULT 10 NOT NULL,
    status text DEFAULT 'queued' NOT NULL,
    progress integer DEFAULT 0 NOT NULL,
    attempts integer DEFAULT 0 NOT NULL,
    max_attempts integer DEFAULT 3 NOT NULL,
    worker_id text,
    lease_expires_at integer,
    heartbeat_at integer,
    cancel_requested integer DEFAULT 0 NOT NULL,
    output_name text DEFAULT 'render.mp4' NOT NULL,
    payload_json text NOT NULL,
    result_json text,
    error_code text,
    error_message text,
    peak_ram_mb real,
    render_speed_fps real,
    started_at integer,
    completed_at integer,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS plugin_record (
    id text PRIMARY KEY,
    name text NOT NULL,
    version text NOT NULL,
    kind text NOT NULL,
    manifest_json text NOT NULL,
    permissions_json text DEFAULT '[]' NOT NULL,
    sha256 text NOT NULL,
    enabled integer DEFAULT 0 NOT NULL,
    approved_at integer,
    last_error text,
    installed_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS performance_sample (
    id text PRIMARY KEY,
    job_id text,
    backend text DEFAULT 'local' NOT NULL,
    preset text DEFAULT '1080p30' NOT NULL,
    scene_count integer DEFAULT 1 NOT NULL,
    duration_sec real DEFAULT 0 NOT NULL,
    render_time_sec real DEFAULT 0 NOT NULL,
    peak_ram_mb real DEFAULT 0 NOT NULL,
    avg_cpu_pct real DEFAULT 0 NOT NULL,
    avg_fps real DEFAULT 0 NOT NULL,
    created_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS workspace_layout (
    id text PRIMARY KEY,
    owner_id text NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    name text NOT NULL,
    layout_json text NOT NULL,
    is_default integer DEFAULT 0 NOT NULL,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS user_preference (
    owner_id text PRIMARY KEY REFERENCES user(id) ON DELETE CASCADE,
    ui_language text DEFAULT 'en' NOT NULL,
    theme text DEFAULT 'light' NOT NULL,
    workspace_mode text DEFAULT 'beginner' NOT NULL,
    low_memory_mode integer DEFAULT 1 NOT NULL,
    preferred_backend text DEFAULT 'local' NOT NULL,
    local_lock_hash text,
    updated_at integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS project_owner_idx ON project (owner_id)`,
  `CREATE INDEX IF NOT EXISTS render_queue_job_status_idx ON render_queue_job (status, priority)`,
  `CREATE INDEX IF NOT EXISTS render_queue_job_lease_idx ON render_queue_job (lease_expires_at)`,
  `CREATE INDEX IF NOT EXISTS account_userId_idx ON account (user_id)`,
  `CREATE INDEX IF NOT EXISTS session_userId_idx ON session (user_id)`,
  `CREATE INDEX IF NOT EXISTS verification_identifier_idx ON verification (identifier)`,
  `CREATE INDEX IF NOT EXISTS animation_job_userId_idx ON animation_job (user_id)`,
  `CREATE INDEX IF NOT EXISTS animation_job_status_idx ON animation_job (status)`,
  `CREATE INDEX IF NOT EXISTS video_asset_userId_idx ON video_asset (user_id)`,
  `CREATE INDEX IF NOT EXISTS site_access_session_expiresAt_idx ON site_access_session (expires_at)`,
  `CREATE INDEX IF NOT EXISTS site_access_session_passwordVersion_idx ON site_access_session (password_version)`,
];

let localDbPromise: Promise<Database> | null = null;

export function getLocalDb(): Promise<Database> {
  if (!localDbPromise) {
    localDbPromise = (async () => {
      const client = createClient({
        url: process.env.LOCAL_SQLITE_URL ?? "file:../../local-dev.db",
      });
      await client.execute("PRAGMA foreign_keys = ON;");
      for (const stmt of INIT_STATEMENTS) {
        await client.execute(stmt);
      }
      return drizzle({ client, relations }) as unknown as Database;
    })();
  }
  return localDbPromise;
}
