import type { Database } from "@manim-app/db";
import { user } from "@manim-app/db/schema/auth";
import {
  siteAccessAttempt,
  siteAccessConfig,
  siteAccessSession,
} from "@manim-app/db/schema/site-access";
import { and, count, eq, gt, isNull, lte, sql } from "drizzle-orm";

export const STUDIO_GUEST_USER_ID = "studio_guest";

/**
 * Ensures the shared Studio workspace user exists in the `user` table so jobs
 * and videos satisfy foreign-key constraints when Better Auth login is disabled.
 * Only call AFTER verifying a valid site-access gate session.
 */
export async function ensureGuestStudioUser(db: Database): Promise<string> {
  await db
    .insert(user)
    .values({
      id: STUDIO_GUEST_USER_ID,
      name: "ManimStudio",
      email: "studio@local.internal",
      emailVerified: true,
    })
    .onConflictDoNothing({ target: user.id });
  return STUDIO_GUEST_USER_ID;
}

export const SITE_ACCESS_COOKIE_NAME = "ms_site_access";
export const SITE_ACCESS_CONFIG_ID = "default";
export const DEFAULT_SESSION_TTL_HOURS = 24;
export const MAX_FAILED_ATTEMPTS = 5;
export const ATTEMPT_WINDOW_MS = 15 * 60 * 1000;
export const LOCKOUT_DURATION_MS = 15 * 60 * 1000;
export const PBKDF2_ITERATIONS = 100_000;
export const MIN_SITE_PASSWORD_LENGTH = 8;
export const MAX_SITE_PASSWORD_LENGTH = 256;

export const INCORRECT_PASSWORD_MESSAGE = "Incorrect password. Please try again.";
export const LOCKED_OUT_MESSAGE = "Too many failed attempts. Please try again later.";
export const NOT_CONFIGURED_MESSAGE =
  "Website access is not configured. Contact the administrator.";

export type SiteAccessEnv = {
  SITE_ACCESS_PASSWORD?: string;
  SITE_ACCESS_PASSWORD_HASH?: string;
  SITE_ADMIN_EMAILS?: string;
  SITE_ACCESS_SESSION_TTL_HOURS?: string | number;
  BETTER_AUTH_SECRET?: string;
  BETTER_AUTH_URL?: string;
  NODE_ENV?: string;
};

export type SiteAccessConfigRow = typeof siteAccessConfig.$inferSelect;
export type SiteAccessSessionRow = typeof siteAccessSession.$inferSelect;

export type ValidSiteAccessSession = {
  id: string;
  passwordVersion: number;
  expiresAt: Date;
  createdAt: Date;
};

export type LockoutStatus = {
  locked: boolean;
  lockedUntil: Date | null;
  retryAfterSec: number;
  remainingAttempts: number;
};

export type SiteAccessAdminSummary = {
  configured: boolean;
  passwordVersion: number;
  updatedAt: Date | null;
  updatedByEmail: string | null;
  activeSessionCount: number;
  lockedIpCount: number;
};

const encoder = new TextEncoder();

function bytesToHex(bytes: Uint8Array): string {
  let hex = "";
  for (let i = 0; i < bytes.length; i += 1) {
    hex += bytes[i]!.toString(16).padStart(2, "0");
  }
  return hex;
}

function hexToBytes(hex: string): Uint8Array | null {
  if (hex.length === 0 || hex.length % 2 !== 0 || !/^[0-9a-f]+$/i.test(hex)) {
    return null;
  }
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i += 1) {
    out[i] = Number.parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

function bytesToBase64Url(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]!);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function timingSafeEqualBytes(a: Uint8Array, b: Uint8Array): boolean {
  if (a.length !== b.length) {
    return false;
  }
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) {
    diff |= a[i]! ^ b[i]!;
  }
  return diff === 0;
}

async function derivePbkdf2Sha256(
  password: string,
  salt: Uint8Array,
  iterations: number,
  keyLengthBytes: number,
): Promise<Uint8Array> {
  const keyMaterial = await crypto.subtle.importKey(
    "raw",
    encoder.encode(password),
    { name: "PBKDF2" },
    false,
    ["deriveBits"],
  );
  const saltBuffer = new Uint8Array(salt);
  const bits = await crypto.subtle.deriveBits(
    {
      name: "PBKDF2",
      hash: "SHA-256",
      salt: saltBuffer,
      iterations,
    },
    keyMaterial,
    keyLengthBytes * 8,
  );
  return new Uint8Array(bits);
}

/**
 * Hash a plaintext password using Web Crypto PBKDF2-HMAC-SHA256.
 * Compatible with Cloudflare Workers (workerd caps PBKDF2 at 100,000 iterations) and Node.js.
 */
export async function hashSitePassword(
  password: string,
  iterations: number = PBKDF2_ITERATIONS,
): Promise<string> {
  const salt = new Uint8Array(16);
  crypto.getRandomValues(salt);
  const derived = await derivePbkdf2Sha256(password, salt, iterations, 32);
  return `pbkdf2-sha256$${iterations}$${bytesToHex(salt)}$${bytesToHex(derived)}`;
}

/**
 * Verify a plaintext password against a stored `pbkdf2-sha256$iterations$saltHex$hashHex` string
 * using constant-time byte comparison.
 */
export async function verifySitePassword(
  password: string,
  storedHash: string | null | undefined,
): Promise<boolean> {
  if (!password || !storedHash) {
    return false;
  }
  const parts = storedHash.split("$");
  if (parts.length !== 4 || parts[0] !== "pbkdf2-sha256") {
    return false;
  }
  const iterations = Number.parseInt(parts[1]!, 10);
  if (!Number.isFinite(iterations) || iterations < 1 || iterations > PBKDF2_ITERATIONS) {
    return false;
  }
  const salt = hexToBytes(parts[2]!);
  const expected = hexToBytes(parts[3]!);
  if (!salt || !expected || salt.length < 8 || expected.length < 16) {
    return false;
  }
  try {
    const actual = await derivePbkdf2Sha256(password, salt, iterations, expected.length);
    return timingSafeEqualBytes(actual, expected);
  } catch {
    return false;
  }
}

export async function sha256Hex(input: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(input));
  return bytesToHex(new Uint8Array(digest));
}

export function generateSessionToken(): string {
  const bytes = new Uint8Array(32);
  crypto.getRandomValues(bytes);
  return bytesToBase64Url(bytes);
}

export function parseSessionTtlHours(raw: string | number | undefined): number {
  const parsed = typeof raw === "number" ? raw : Number.parseFloat(String(raw ?? ""));
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return DEFAULT_SESSION_TTL_HOURS;
  }
  return Math.min(Math.max(Math.round(parsed), 1), 720);
}

export function parseCookie(cookieHeader: string | null, name: string): string | null {
  if (!cookieHeader) {
    return null;
  }
  const target = `${name}=`;
  const parts = cookieHeader.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(target)) {
      const value = trimmed.slice(target.length).trim();
      if (!value) {
        return null;
      }
      try {
        return decodeURIComponent(value);
      } catch {
        return value;
      }
    }
  }
  return null;
}

export function getSiteAccessCookieToken(request: Request): string | null {
  return parseCookie(request.headers.get("cookie"), SITE_ACCESS_COOKIE_NAME);
}

export function isSecureRequest(request: Request, nodeEnv?: string): boolean {
  if (nodeEnv === "production") {
    return true;
  }
  const forwardedProto = request.headers.get("x-forwarded-proto")?.split(",")[0]?.trim();
  if (forwardedProto === "https") {
    return true;
  }
  try {
    return new URL(request.url).protocol === "https:";
  } catch {
    return false;
  }
}

export function buildSessionCookie(
  token: string,
  options: { maxAgeSec?: number; secure: boolean; sessionOnly?: boolean },
): string {
  const parts = [
    `${SITE_ACCESS_COOKIE_NAME}=${encodeURIComponent(token)}`,
    "Path=/",
    "HttpOnly",
    "SameSite=Lax",
  ];
  if (!options.sessionOnly && typeof options.maxAgeSec === "number") {
    parts.push(`Max-Age=${Math.max(0, Math.floor(options.maxAgeSec))}`);
  }
  if (options.secure) {
    parts.push("Secure");
  }
  return parts.join("; ");
}

export function buildClearSessionCookie(secure: boolean): string {
  const parts = [
    `${SITE_ACCESS_COOKIE_NAME}=`,
    "Path=/",
    "HttpOnly",
    "SameSite=Lax",
    "Max-Age=0",
  ];
  if (secure) {
    parts.push("Secure");
  }
  return parts.join("; ");
}

export function applySecurityHeaders(headers: Headers): void {
  headers.set("Cache-Control", "no-store, max-age=0");
  headers.set("Pragma", "no-cache");
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("X-Frame-Options", "DENY");
  headers.set("Referrer-Policy", "same-origin");
}

export function jsonNoStore(
  body: unknown,
  init: ResponseInit = {},
): Response {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json; charset=utf-8");
  applySecurityHeaders(headers);
  return new Response(JSON.stringify(body), {
    ...init,
    headers,
  });
}

/**
 * Strictly validates relative redirect targets to prevent open redirects and loops.
 */
export function sanitizeRedirectPath(raw: string | null | undefined): string {
  if (!raw || typeof raw !== "string") {
    return "/studio";
  }
  const trimmed = raw.trim();
  if (
    trimmed.length === 0 ||
    !trimmed.startsWith("/") ||
    trimmed.startsWith("//") ||
    trimmed.startsWith("/\\") ||
    trimmed.includes("\r") ||
    trimmed.includes("\n") ||
    trimmed.includes("\\")
  ) {
    return "/studio";
  }

  let parsed: URL;
  try {
    parsed = new URL(trimmed, "http://internal.local");
  } catch {
    return "/studio";
  }
  if (parsed.origin !== "http://internal.local") {
    return "/studio";
  }

  const pathname = parsed.pathname;
  if (
    pathname === "/" ||
    pathname === "/unlock" ||
    pathname.startsWith("/unlock/") ||
    pathname.startsWith("/api/") ||
    pathname.startsWith("/_serverFn")
  ) {
    return "/studio";
  }
  return `${pathname}${parsed.search}${parsed.hash}`;
}

export function isAdminEmail(
  email: string | null | undefined,
  allowlistEnv: string | undefined,
): boolean {
  if (!email || !allowlistEnv) {
    return false;
  }
  const normalized = email.trim().toLowerCase();
  if (!normalized) {
    return false;
  }
  const allowlist = allowlistEnv
    .split(",")
    .map((entry) => entry.trim().toLowerCase())
    .filter((entry) => entry.length > 0);
  return allowlist.includes(normalized);
}

export function getClientIp(request: Request): string {
  const cfIp = request.headers.get("cf-connecting-ip")?.trim();
  if (cfIp) {
    return cfIp;
  }
  const forwardedFor = request.headers.get("x-forwarded-for")?.split(",")[0]?.trim();
  if (forwardedFor) {
    return forwardedFor;
  }
  const realIp = request.headers.get("x-real-ip")?.trim();
  if (realIp) {
    return realIp;
  }
  return "local";
}

export async function getClientIpHash(request: Request, secret: string): Promise<string> {
  const ip = getClientIp(request);
  return sha256Hex(`${secret || "site-access-default-salt"}:${ip}`);
}

export function verifySameOriginCsrf(request: Request, allowedOrigins: string[] = []): boolean {
  const method = request.method.toUpperCase();
  if (method === "GET" || method === "HEAD" || method === "OPTIONS") {
    return true;
  }

  const normalizedAllowed = new Set<string>();
  try {
    normalizedAllowed.add(new URL(request.url).origin.toLowerCase());
  } catch {
    // ignore malformed URL
  }
  for (const raw of allowedOrigins) {
    if (!raw) continue;
    try {
      normalizedAllowed.add(new URL(raw).origin.toLowerCase());
    } catch {
      // ignore malformed origin
    }
  }

  const originHeader = request.headers.get("origin");
  if (originHeader) {
    if (originHeader === "null") {
      return false;
    }
    try {
      return normalizedAllowed.has(new URL(originHeader).origin.toLowerCase());
    } catch {
      return false;
    }
  }

  const secFetchSite = request.headers.get("sec-fetch-site")?.trim().toLowerCase();
  if (secFetchSite === "cross-site") {
    return false;
  }
  return true;
}

const EXEMPT_EXACT_PATHS = new Set([
  "/unlock",
  "/unlock/",
  "/api/site-access/status",
  "/api/site-access/unlock",
  "/api/site-access/logout",
  "/api/renderer/register",
  "/favicon.ico",
  "/favicon.svg",
  "/robots.txt",
]);

const EXEMPT_PREFIXES = [
  "/assets/",
  "/@vite/",
  "/@fs/",
  "/@id/",
  "/@react-refresh",
  "/__vite",
  "/__tanstack",
  "/src/",
  "/node_modules/",
];

const STATIC_EXT_RE = /\.(?:css|js|mjs|map|png|jpg|jpeg|gif|svg|ico|webp|woff|woff2|ttf|otf)$/i;

export function isExemptPath(pathname: string): boolean {
  if (!pathname || pathname.includes("..") || pathname.includes("\\")) {
    return false;
  }
  if (EXEMPT_EXACT_PATHS.has(pathname)) {
    return true;
  }
  if (pathname.startsWith("/api/worker/")) {
    return true;
  }
  for (const prefix of EXEMPT_PREFIXES) {
    if (pathname.startsWith(prefix)) {
      // Never exempt API endpoints accidentally matched under a prefix
      if (pathname.includes("/api/")) {
        return false;
      }
      return true;
    }
  }
  if (!pathname.startsWith("/api/") && !pathname.startsWith("/_serverFn") && STATIC_EXT_RE.test(pathname)) {
    return false;
  }
  return false;
}

export function isHtmlNavigationRequest(request: Request, pathname: string): boolean {
  const method = request.method.toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    return false;
  }
  if (pathname.startsWith("/api/") || pathname.startsWith("/_serverFn")) {
    return false;
  }
  const accept = request.headers.get("accept") ?? "";
  if (accept.includes("text/html") || accept.includes("application/xhtml+xml")) {
    return true;
  }
  const secFetchDest = request.headers.get("sec-fetch-dest")?.toLowerCase();
  if (secFetchDest === "document") {
    return true;
  }
  return false;
}

export async function getSiteAccessConfig(db: Database): Promise<SiteAccessConfigRow | null> {
  const [row] = await db
    .select()
    .from(siteAccessConfig)
    .where(eq(siteAccessConfig.id, SITE_ACCESS_CONFIG_ID))
    .limit(1);
  return row ?? null;
}

/**
 * Ensures the singleton `site_access_config` row exists by seeding once from env.
 * Returns `null` when neither the DB nor env has a configured password (fail closed).
 */
export async function ensureSiteAccessConfig(
  db: Database,
  env: SiteAccessEnv,
): Promise<SiteAccessConfigRow | null> {
  const existing = await getSiteAccessConfig(db);
  if (existing) {
    return existing;
  }

  let initialHash: string | null = null;
  const envHash = env.SITE_ACCESS_PASSWORD_HASH?.trim();
  const envPassword = env.SITE_ACCESS_PASSWORD;

  if (envHash && envHash.startsWith("pbkdf2-sha256$")) {
    initialHash = envHash;
  } else if (typeof envPassword === "string" && envPassword.length > 0) {
    initialHash = await hashSitePassword(envPassword);
  }

  if (!initialHash) {
    return null;
  }

  await db
    .insert(siteAccessConfig)
    .values({
      id: SITE_ACCESS_CONFIG_ID,
      passwordHash: initialHash,
      passwordVersion: 1,
      updatedByEmail: "env-bootstrap",
    })
    .onConflictDoNothing({ target: siteAccessConfig.id });

  return getSiteAccessConfig(db);
}

export async function getValidSiteAccessSession(
  db: Database,
  token: string | null,
  nowMs: number = Date.now(),
): Promise<ValidSiteAccessSession | null> {
  if (!token) {
    return null;
  }
  const config = await getSiteAccessConfig(db);
  if (!config) {
    return null;
  }
  const tokenHash = await sha256Hex(token);
  const [row] = await db
    .select()
    .from(siteAccessSession)
    .where(eq(siteAccessSession.tokenHash, tokenHash))
    .limit(1);

  if (!row) {
    return null;
  }
  if (row.revokedAt !== null) {
    return null;
  }
  if (row.passwordVersion !== config.passwordVersion) {
    return null;
  }
  if (row.expiresAt.getTime() <= nowMs) {
    return null;
  }

  return {
    id: row.id,
    passwordVersion: row.passwordVersion,
    expiresAt: row.expiresAt,
    createdAt: row.createdAt,
  };
}

export async function checkAttemptLockout(
  db: Database,
  ipHash: string,
  nowMs: number = Date.now(),
): Promise<LockoutStatus> {
  const [row] = await db
    .select()
    .from(siteAccessAttempt)
    .where(eq(siteAccessAttempt.ipHash, ipHash))
    .limit(1);

  if (!row) {
    return {
      locked: false,
      lockedUntil: null,
      retryAfterSec: 0,
      remainingAttempts: MAX_FAILED_ATTEMPTS,
    };
  }

  if (row.lockedUntil && row.lockedUntil.getTime() > nowMs) {
    const retryAfterSec = Math.max(1, Math.ceil((row.lockedUntil.getTime() - nowMs) / 1000));
    return {
      locked: true,
      lockedUntil: row.lockedUntil,
      retryAfterSec,
      remainingAttempts: 0,
    };
  }

  const windowExpired = nowMs - row.windowStartedAt.getTime() >= ATTEMPT_WINDOW_MS;
  if (windowExpired || row.lockedUntil !== null) {
    return {
      locked: false,
      lockedUntil: null,
      retryAfterSec: 0,
      remainingAttempts: MAX_FAILED_ATTEMPTS,
    };
  }

  return {
    locked: false,
    lockedUntil: null,
    retryAfterSec: 0,
    remainingAttempts: Math.max(0, MAX_FAILED_ATTEMPTS - row.failedCount),
  };
}

export async function recordFailedAttempt(
  db: Database,
  ipHash: string,
  nowMs: number = Date.now(),
): Promise<LockoutStatus> {
  const [row] = await db
    .select()
    .from(siteAccessAttempt)
    .where(eq(siteAccessAttempt.ipHash, ipHash))
    .limit(1);

  const now = new Date(nowMs);
  const windowExpired =
    !row ||
    nowMs - row.windowStartedAt.getTime() >= ATTEMPT_WINDOW_MS ||
    (row.lockedUntil !== null && row.lockedUntil.getTime() <= nowMs);

  const nextCount = windowExpired ? 1 : row.failedCount + 1;
  const windowStartedAt = windowExpired ? now : row.windowStartedAt;
  const shouldLock = nextCount >= MAX_FAILED_ATTEMPTS;
  const lockedUntil = shouldLock ? new Date(nowMs + LOCKOUT_DURATION_MS) : null;

  await db
    .insert(siteAccessAttempt)
    .values({
      ipHash,
      failedCount: nextCount,
      windowStartedAt,
      lockedUntil,
      updatedAt: now,
    })
    .onConflictDoUpdate({
      target: siteAccessAttempt.ipHash,
      set: {
        failedCount: nextCount,
        windowStartedAt,
        lockedUntil,
        updatedAt: now,
      },
    });

  return {
    locked: shouldLock,
    lockedUntil,
    retryAfterSec: shouldLock ? Math.ceil(LOCKOUT_DURATION_MS / 1000) : 0,
    remainingAttempts: Math.max(0, MAX_FAILED_ATTEMPTS - nextCount),
  };
}

export async function clearFailedAttempts(db: Database, ipHash: string): Promise<void> {
  await db.delete(siteAccessAttempt).where(eq(siteAccessAttempt.ipHash, ipHash));
}

export async function createSiteAccessSession(
  db: Database,
  config: SiteAccessConfigRow,
  meta: {
    ipHash: string;
    userAgent: string | null;
    ttlHours: number;
    nowMs?: number;
  },
): Promise<{ id: string; token: string; expiresAt: Date; maxAgeSec: number }> {
  const nowMs = meta.nowMs ?? Date.now();
  const maxAgeSec = Math.max(60, Math.round(meta.ttlHours * 3600));
  const token = generateSessionToken();
  const tokenHash = await sha256Hex(token);
  const id = `sas_${crypto.randomUUID().replace(/-/g, "")}`;
  const createdAt = new Date(nowMs);
  const expiresAt = new Date(nowMs + maxAgeSec * 1000);

  await db.insert(siteAccessSession).values({
    id,
    tokenHash,
    passwordVersion: config.passwordVersion,
    ipHash: meta.ipHash,
    userAgent: meta.userAgent ? meta.userAgent.slice(0, 512) : null,
    createdAt,
    expiresAt,
    revokedAt: null,
  });

  return { id, token, expiresAt, maxAgeSec };
}

export async function revokeSiteAccessSessionByToken(
  db: Database,
  token: string | null,
  nowMs: number = Date.now(),
): Promise<void> {
  if (!token) {
    return;
  }
  const tokenHash = await sha256Hex(token);
  await db
    .update(siteAccessSession)
    .set({ revokedAt: new Date(nowMs) })
    .where(and(eq(siteAccessSession.tokenHash, tokenHash), isNull(siteAccessSession.revokedAt)));
}

export type RotatePasswordResult =
  | {
      ok: true;
      passwordVersion: number;
      revokedSessions: boolean;
      newSession: { token: string; expiresAt: Date; maxAgeSec: number } | null;
    }
  | {
      ok: false;
      reason: "not_configured" | "locked_out" | "invalid_current_password" | "weak_password";
      message: string;
      retryAfterSec?: number;
      lockedUntil?: Date | null;
    };

export async function rotateSiteAccessPassword(
  db: Database,
  opts: {
    currentPassword: string;
    newPassword: string;
    adminEmail: string;
    ipHash: string;
    keepCurrentSession: boolean;
    userAgent: string | null;
    ttlHours: number;
    nowMs?: number;
  },
): Promise<RotatePasswordResult> {
  const nowMs = opts.nowMs ?? Date.now();
  const config = await getSiteAccessConfig(db);
  if (!config) {
    return {
      ok: false,
      reason: "not_configured",
      message: NOT_CONFIGURED_MESSAGE,
    };
  }

  const lockout = await checkAttemptLockout(db, opts.ipHash, nowMs);
  if (lockout.locked) {
    return {
      ok: false,
      reason: "locked_out",
      message: LOCKED_OUT_MESSAGE,
      retryAfterSec: lockout.retryAfterSec,
      lockedUntil: lockout.lockedUntil,
    };
  }

  if (
    typeof opts.newPassword !== "string" ||
    opts.newPassword.length < MIN_SITE_PASSWORD_LENGTH ||
    opts.newPassword.length > MAX_SITE_PASSWORD_LENGTH
  ) {
    return {
      ok: false,
      reason: "weak_password",
      message: `New password must be between ${MIN_SITE_PASSWORD_LENGTH} and ${MAX_SITE_PASSWORD_LENGTH} characters.`,
    };
  }

  const currentValid = await verifySitePassword(opts.currentPassword, config.passwordHash);
  if (!currentValid) {
    const updated = await recordFailedAttempt(db, opts.ipHash, nowMs);
    return {
      ok: false,
      reason: updated.locked ? "locked_out" : "invalid_current_password",
      message: updated.locked ? LOCKED_OUT_MESSAGE : INCORRECT_PASSWORD_MESSAGE,
      retryAfterSec: updated.retryAfterSec,
      lockedUntil: updated.lockedUntil,
    };
  }

  await clearFailedAttempts(db, opts.ipHash);

  const newHash = await hashSitePassword(opts.newPassword);
  const now = new Date(nowMs);
  const previousVersion = config.passwordVersion;

  // Bump password_version FIRST so any concurrent request with an old token fails immediately.
  await db
    .update(siteAccessConfig)
    .set({
      passwordHash: newHash,
      passwordVersion: sql`${siteAccessConfig.passwordVersion} + 1`,
      updatedAt: now,
      updatedByEmail: opts.adminEmail,
    })
    .where(eq(siteAccessConfig.id, SITE_ACCESS_CONFIG_ID));

  await db
    .update(siteAccessSession)
    .set({ revokedAt: now })
    .where(
      and(
        isNull(siteAccessSession.revokedAt),
        lte(siteAccessSession.passwordVersion, previousVersion),
      ),
    );

  const updatedConfig = await getSiteAccessConfig(db);
  if (!updatedConfig) {
    return {
      ok: false,
      reason: "not_configured",
      message: NOT_CONFIGURED_MESSAGE,
    };
  }

  const newSession = opts.keepCurrentSession
    ? await createSiteAccessSession(db, updatedConfig, {
        ipHash: opts.ipHash,
        userAgent: opts.userAgent,
        ttlHours: opts.ttlHours,
        nowMs,
      })
    : null;

  return {
    ok: true,
    passwordVersion: updatedConfig.passwordVersion,
    revokedSessions: true,
    newSession: newSession
      ? {
          token: newSession.token,
          expiresAt: newSession.expiresAt,
          maxAgeSec: newSession.maxAgeSec,
        }
      : null,
  };
}

export async function revokeAllSiteAccessSessions(
  db: Database,
  opts: {
    adminEmail: string;
    keepCurrentSession: boolean;
    ipHash: string;
    userAgent: string | null;
    ttlHours: number;
    nowMs?: number;
  },
): Promise<{
  ok: boolean;
  passwordVersion: number;
  newSession: { token: string; expiresAt: Date; maxAgeSec: number } | null;
}> {
  const nowMs = opts.nowMs ?? Date.now();
  const config = await getSiteAccessConfig(db);
  if (!config) {
    return { ok: false, passwordVersion: 0, newSession: null };
  }

  const now = new Date(nowMs);
  const previousVersion = config.passwordVersion;

  await db
    .update(siteAccessConfig)
    .set({
      passwordVersion: sql`${siteAccessConfig.passwordVersion} + 1`,
      updatedAt: now,
      updatedByEmail: opts.adminEmail,
    })
    .where(eq(siteAccessConfig.id, SITE_ACCESS_CONFIG_ID));

  await db
    .update(siteAccessSession)
    .set({ revokedAt: now })
    .where(
      and(
        isNull(siteAccessSession.revokedAt),
        lte(siteAccessSession.passwordVersion, previousVersion),
      ),
    );

  const updatedConfig = await getSiteAccessConfig(db);
  if (!updatedConfig) {
    return { ok: false, passwordVersion: 0, newSession: null };
  }

  const newSession = opts.keepCurrentSession
    ? await createSiteAccessSession(db, updatedConfig, {
        ipHash: opts.ipHash,
        userAgent: opts.userAgent,
        ttlHours: opts.ttlHours,
        nowMs,
      })
    : null;

  return {
    ok: true,
    passwordVersion: updatedConfig.passwordVersion,
    newSession: newSession
      ? {
          token: newSession.token,
          expiresAt: newSession.expiresAt,
          maxAgeSec: newSession.maxAgeSec,
        }
      : null,
  };
}

export async function getSiteAccessAdminSummary(
  db: Database,
  nowMs: number = Date.now(),
): Promise<SiteAccessAdminSummary> {
  const config = await getSiteAccessConfig(db);
  if (!config) {
    return {
      configured: false,
      passwordVersion: 0,
      updatedAt: null,
      updatedByEmail: null,
      activeSessionCount: 0,
      lockedIpCount: 0,
    };
  }

  const now = new Date(nowMs);
  const [activeRow] = await db
    .select({ value: count() })
    .from(siteAccessSession)
    .where(
      and(
        eq(siteAccessSession.passwordVersion, config.passwordVersion),
        isNull(siteAccessSession.revokedAt),
        gt(siteAccessSession.expiresAt, now),
      ),
    );

  const [lockedRow] = await db
    .select({ value: count() })
    .from(siteAccessAttempt)
    .where(gt(siteAccessAttempt.lockedUntil, now));

  return {
    configured: true,
    passwordVersion: config.passwordVersion,
    updatedAt: config.updatedAt,
    updatedByEmail: config.updatedByEmail,
    activeSessionCount: Number(activeRow?.value ?? 0),
    lockedIpCount: Number(lockedRow?.value ?? 0),
  };
}
