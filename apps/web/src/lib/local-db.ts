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
