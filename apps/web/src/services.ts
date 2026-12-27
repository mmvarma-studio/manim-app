import { createAuth as createConfiguredAuth } from "@manim-app/auth";
import {
  type SiteAccessEnv,
  getSiteAccessCookieToken,
  getValidSiteAccessSession,
  isAdminEmail,
  parseSessionTtlHours,
} from "@manim-app/auth/site-access";
import { type Database, createDb } from "@manim-app/db";

import { ENV } from "./env.server";

export async function getDb(): Promise<Database> {
  if (ENV?.DB) {
    return createDb(ENV);
  }
  const { getLocalDb } = await import("./lib/local-db");
  return getLocalDb();
}

export async function createAuth(database?: Database) {
  return createConfiguredAuth(ENV, database ?? (await getDb()));
}

export function getSiteAccessEnv(): SiteAccessEnv {
  const envAny = ENV as unknown as SiteAccessEnv;
  return {
    SITE_ACCESS_PASSWORD: envAny.SITE_ACCESS_PASSWORD,
    SITE_ACCESS_PASSWORD_HASH: envAny.SITE_ACCESS_PASSWORD_HASH,
    SITE_ADMIN_EMAILS: envAny.SITE_ADMIN_EMAILS,
    SITE_ACCESS_SESSION_TTL_HOURS: envAny.SITE_ACCESS_SESSION_TTL_HOURS,
    BETTER_AUTH_SECRET: envAny.BETTER_AUTH_SECRET,
    BETTER_AUTH_URL: envAny.BETTER_AUTH_URL,
    NODE_ENV: envAny.NODE_ENV,
  };
}

export function getSiteAccessTtlHours(): number {
  return parseSessionTtlHours(getSiteAccessEnv().SITE_ACCESS_SESSION_TTL_HOURS);
}

export function getAllowedOrigins(request: Request): string[] {
  const origins: string[] = [];
  try {
    origins.push(new URL(request.url).origin);
  } catch {
    // ignore
  }
  const envUrl = getSiteAccessEnv().BETTER_AUTH_URL;
  if (envUrl) {
    origins.push(envUrl);
  }
  return origins;
}

export function isCurrentUserSiteAdmin(email: string | null | undefined): boolean {
  return isAdminEmail(email, getSiteAccessEnv().SITE_ADMIN_EMAILS);
}

export function getVideosBucket(): R2Bucket | undefined {
  const envAny = ENV as unknown as { VIDEOS_BUCKET?: R2Bucket };
  return envAny?.VIDEOS_BUCKET;
}

export function getRenderWebhookSecret(): string {
  const envAny = ENV as unknown as { RENDER_WEBHOOK_SECRET?: string };
  return envAny?.RENDER_WEBHOOK_SECRET?.trim() ?? "";
}

export async function getSiteAccessSessionFromRequest(request: Request, database?: Database) {
  const db = database ?? (await getDb());
  const token = getSiteAccessCookieToken(request);
  return getValidSiteAccessSession(db, token);
}
