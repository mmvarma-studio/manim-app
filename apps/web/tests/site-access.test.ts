import { createClient } from "@libsql/client";
import type { Database } from "@manim-app/db";
import { relations } from "@manim-app/db/relations";
import { drizzle } from "drizzle-orm/libsql";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  ATTEMPT_WINDOW_MS,
  LOCKOUT_DURATION_MS,
  MAX_FAILED_ATTEMPTS,
  SITE_ACCESS_COOKIE_NAME,
  buildClearSessionCookie,
  buildSessionCookie,
  checkAttemptLockout,
  clearFailedAttempts,
  createSiteAccessSession,
  ensureSiteAccessConfig,
  getSiteAccessAdminSummary,
  getValidSiteAccessSession,
  hashSitePassword,
  isAdminEmail,
  isExemptPath,
  parseCookie,
  recordFailedAttempt,
  revokeAllSiteAccessSessions,
  revokeSiteAccessSessionByToken,
  rotateSiteAccessPassword,
  sanitizeRedirectPath,
  sha256Hex,
  verifySameOriginCsrf,
  verifySitePassword,
} from "@manim-app/auth/site-access";

async function createMemoryDb(): Promise<{ db: Database; close: () => void }> {
  const client = createClient({ url: ":memory:" });
  await client.execute(`CREATE TABLE site_access_config (
    id text PRIMARY KEY,
    password_hash text NOT NULL,
    password_version integer DEFAULT 1 NOT NULL,
    updated_at integer NOT NULL,
    updated_by_email text
  )`);
  await client.execute(`CREATE TABLE site_access_session (
    id text PRIMARY KEY,
    token_hash text NOT NULL UNIQUE,
    password_version integer NOT NULL,
    ip_hash text,
    user_agent text,
    created_at integer NOT NULL,
    expires_at integer NOT NULL,
    revoked_at integer
  )`);
  await client.execute(`CREATE TABLE site_access_attempt (
    ip_hash text PRIMARY KEY,
    failed_count integer DEFAULT 0 NOT NULL,
    window_started_at integer NOT NULL,
    locked_until integer,
    updated_at integer NOT NULL
  )`);
  const db = drizzle({ client, relations }) as unknown as Database;
  return { db, close: () => client.close() };
}

describe("site-access crypto & helpers", () => {
  it("hashes and verifies passwords with PBKDF2-SHA256", async () => {
    const hash = await hashSitePassword("SuperSecret!2026");
    expect(hash.startsWith("pbkdf2-sha256$100000$")).toBe(true);
    expect(hash).not.toContain("SuperSecret!2026");

    expect(await verifySitePassword("SuperSecret!2026", hash)).toBe(true);
    expect(await verifySitePassword("WrongPassword!2026", hash)).toBe(false);
    expect(await verifySitePassword("", hash)).toBe(false);
    expect(await verifySitePassword("SuperSecret!2026", "malformed")).toBe(false);
  });

  it("produces unique salts for the same password", async () => {
    const h1 = await hashSitePassword("SamePassword123");
    const h2 = await hashSitePassword("SamePassword123");
    expect(h1).not.toBe(h2);
  });

  it("sanitizes redirect paths to prevent open redirects and loops", () => {
    expect(sanitizeRedirectPath("/dashboard")).toBe("/dashboard");
    expect(sanitizeRedirectPath("/studio?scene=1#top")).toBe("/studio?scene=1#top");
    expect(sanitizeRedirectPath("//evil.com/phish")).toBe("/studio");
    expect(sanitizeRedirectPath("https://evil.com")).toBe("/studio");
    expect(sanitizeRedirectPath("/\\evil.com")).toBe("/studio");
    expect(sanitizeRedirectPath("/unlock")).toBe("/studio");
    expect(sanitizeRedirectPath("/unlock?redirect=/")).toBe("/studio");
    expect(sanitizeRedirectPath("/api/trpc/healthCheck")).toBe("/studio");
    expect(sanitizeRedirectPath("/_serverFn/test")).toBe("/studio");
    expect(sanitizeRedirectPath(null)).toBe("/studio");
  });

  it("checks admin email allowlist case-insensitively", () => {
    expect(isAdminEmail("Admin@Example.com", " owner@example.com , admin@example.com ")).toBe(true);
    expect(isAdminEmail("user@example.com", "admin@example.com")).toBe(false);
    expect(isAdminEmail("admin@example.com", "")).toBe(false);
    expect(isAdminEmail(null, "admin@example.com")).toBe(false);
  });

  it("parses and builds secure HttpOnly SameSite cookies", () => {
    const cookie = buildSessionCookie("abc-123_xyz", { maxAgeSec: 86400, secure: true });
    expect(cookie).toContain(`${SITE_ACCESS_COOKIE_NAME}=abc-123_xyz`);
    expect(cookie).toContain("HttpOnly");
    expect(cookie).toContain("SameSite=Lax");
    expect(cookie).toContain("Secure");
    expect(cookie).toContain("Path=/");
    expect(cookie).toContain("Max-Age=86400");

    const sessionCookie = buildSessionCookie("abc-123_xyz", {
      maxAgeSec: 86400,
      secure: true,
      sessionOnly: true,
    });
    expect(sessionCookie).toContain(`${SITE_ACCESS_COOKIE_NAME}=abc-123_xyz`);
    expect(sessionCookie).toContain("HttpOnly");
    expect(sessionCookie).toContain("SameSite=Lax");
    expect(sessionCookie).toContain("Secure");
    expect(sessionCookie).toContain("Path=/");
    expect(sessionCookie).not.toContain("Max-Age");

    expect(parseCookie(`other=1; ${SITE_ACCESS_COOKIE_NAME}=abc-123_xyz`, SITE_ACCESS_COOKIE_NAME)).toBe(
      "abc-123_xyz",
    );
    expect(buildClearSessionCookie(false)).toContain("Max-Age=0");
    expect(buildClearSessionCookie(false)).not.toContain("Secure");
  });

  it("validates same-origin CSRF headers on mutating requests", () => {
    const getReq = new Request("https://app.example.com/api/trpc/healthCheck", {
      method: "GET",
      headers: { Origin: "https://evil.example.com" },
    });
    expect(verifySameOriginCsrf(getReq, ["https://app.example.com"])).toBe(true);

    const sameOriginPost = new Request("https://app.example.com/api/site-access/unlock", {
      method: "POST",
      headers: { Origin: "https://app.example.com" },
    });
    expect(verifySameOriginCsrf(sameOriginPost, ["https://app.example.com"])).toBe(true);

    const crossOriginPost = new Request("https://app.example.com/api/site-access/unlock", {
      method: "POST",
      headers: { Origin: "https://evil.example.com" },
    });
    expect(verifySameOriginCsrf(crossOriginPost, ["https://app.example.com"])).toBe(false);

    const crossSiteFetchPost = new Request("https://app.example.com/api/site-access/unlock", {
      method: "POST",
      headers: { "Sec-Fetch-Site": "cross-site" },
    });
    expect(verifySameOriginCsrf(crossSiteFetchPost, ["https://app.example.com"])).toBe(false);
  });

  it("only exempts unlock page, gate APIs, and safe static assets", () => {
    expect(isExemptPath("/unlock")).toBe(true);
    expect(isExemptPath("/api/site-access/unlock")).toBe(true);
    expect(isExemptPath("/api/site-access/status")).toBe(true);
    expect(isExemptPath("/api/site-access/logout")).toBe(true);
    expect(isExemptPath("/assets/index-abc.js")).toBe(true);
    expect(isExemptPath("/")).toBe(false);
    expect(isExemptPath("/dashboard")).toBe(false);
    expect(isExemptPath("/api/trpc/healthCheck")).toBe(false);
    expect(isExemptPath("/api/auth/get-session")).toBe(false);
    expect(isExemptPath("/api/videos/123")).toBe(false);
    expect(isExemptPath("/assets/../api/trpc/healthCheck")).toBe(false);
  });
});

describe("site-access DB lifecycle", () => {
  let db: Database;
  let close: () => void;

  beforeEach(async () => {
    const setup = await createMemoryDb();
    db = setup.db;
    close = setup.close;
  });

  afterEach(() => {
    close();
  });

  it("fails closed when unconfigured and seeds once from env", async () => {
    expect(await ensureSiteAccessConfig(db, {})).toBeNull();

    const seeded = await ensureSiteAccessConfig(db, {
      SITE_ACCESS_PASSWORD: "InitialPassword!1",
    });
    expect(seeded).not.toBeNull();
    expect(seeded!.passwordVersion).toBe(1);
    expect(await verifySitePassword("InitialPassword!1", seeded!.passwordHash)).toBe(true);

    // Calling again with a different env value does NOT overwrite DB config
    const again = await ensureSiteAccessConfig(db, {
      SITE_ACCESS_PASSWORD: "DifferentPassword!2",
    });
    expect(again!.passwordHash).toBe(seeded!.passwordHash);
  });

  it("tracks sessions, enforces expiry, and revokes on logout", async () => {
    const config = (await ensureSiteAccessConfig(db, {
      SITE_ACCESS_PASSWORD: "InitialPassword!1",
    }))!;
    const now = Date.now();
    const ipHash = await sha256Hex("secret:1.2.3.4");
    const session = await createSiteAccessSession(db, config, {
      ipHash,
      userAgent: "vitest",
      ttlHours: 24,
      nowMs: now,
    });

    expect(await getValidSiteAccessSession(db, session.token, now)).not.toBeNull();
    // Expired 24h later
    expect(await getValidSiteAccessSession(db, session.token, now + 24 * 3600 * 1000)).toBeNull();

    await revokeSiteAccessSessionByToken(db, session.token, now + 1000);
    expect(await getValidSiteAccessSession(db, session.token, now + 2000)).toBeNull();
  });

  it("rate-limits and locks out after 5 failed attempts for 15 minutes", async () => {
    const ipHash = await sha256Hex("secret:5.6.7.8");
    const start = Date.now();

    for (let i = 1; i < MAX_FAILED_ATTEMPTS; i += 1) {
      const res = await recordFailedAttempt(db, ipHash, start + i * 1000);
      expect(res.locked).toBe(false);
      expect(res.remainingAttempts).toBe(MAX_FAILED_ATTEMPTS - i);
    }

    const locked = await recordFailedAttempt(db, ipHash, start + 5000);
    expect(locked.locked).toBe(true);
    expect(locked.retryAfterSec).toBe(Math.ceil(LOCKOUT_DURATION_MS / 1000));

    const check = await checkAttemptLockout(db, ipHash, start + 10_000);
    expect(check.locked).toBe(true);

    // After lockout expires
    const afterLockout = await checkAttemptLockout(
      db,
      ipHash,
      start + 5000 + LOCKOUT_DURATION_MS + 1,
    );
    expect(afterLockout.locked).toBe(false);

    // Window expiry resets counter
    const afterWindow = await recordFailedAttempt(db, ipHash, start + ATTEMPT_WINDOW_MS + 60_000);
    expect(afterWindow.locked).toBe(false);
    expect(afterWindow.remainingAttempts).toBe(MAX_FAILED_ATTEMPTS - 1);

    await clearFailedAttempts(db, ipHash);
    expect((await checkAttemptLockout(db, ipHash, start + ATTEMPT_WINDOW_MS + 61_000)).remainingAttempts).toBe(
      MAX_FAILED_ATTEMPTS,
    );
  });

  it("rotates password, bumps version, and revokes existing sessions", async () => {
    const config = (await ensureSiteAccessConfig(db, {
      SITE_ACCESS_PASSWORD: "OldPassword!123",
    }))!;
    const ipHash = await sha256Hex("secret:9.9.9.9");
    const now = Date.now();

    const s1 = await createSiteAccessSession(db, config, {
      ipHash,
      userAgent: "browser-1",
      ttlHours: 24,
      nowMs: now,
    });
    const s2 = await createSiteAccessSession(db, config, {
      ipHash,
      userAgent: "browser-2",
      ttlHours: 24,
      nowMs: now,
    });

    const badRotate = await rotateSiteAccessPassword(db, {
      currentPassword: "WrongCurrentPassword",
      newPassword: "NewPassword!456",
      adminEmail: "admin@example.com",
      ipHash,
      keepCurrentSession: true,
      userAgent: "browser-1",
      ttlHours: 24,
      nowMs: now + 1000,
    });
    expect(badRotate.ok).toBe(false);

    const goodRotate = await rotateSiteAccessPassword(db, {
      currentPassword: "OldPassword!123",
      newPassword: "NewPassword!456",
      adminEmail: "admin@example.com",
      ipHash,
      keepCurrentSession: true,
      userAgent: "browser-1",
      ttlHours: 24,
      nowMs: now + 2000,
    });
    expect(goodRotate.ok).toBe(true);
    if (!goodRotate.ok) return;

    expect(goodRotate.passwordVersion).toBe(2);
    expect(await getValidSiteAccessSession(db, s1.token, now + 3000)).toBeNull();
    expect(await getValidSiteAccessSession(db, s2.token, now + 3000)).toBeNull();
    expect(await getValidSiteAccessSession(db, goodRotate.newSession!.token, now + 3000)).not.toBeNull();

    const summary = await getSiteAccessAdminSummary(db, now + 3000);
    expect(summary.activeSessionCount).toBe(1);
    expect(summary.passwordVersion).toBe(2);
    expect(summary.updatedByEmail).toBe("admin@example.com");

    const revokeAll = await revokeAllSiteAccessSessions(db, {
      adminEmail: "admin@example.com",
      keepCurrentSession: false,
      ipHash,
      userAgent: "browser-1",
      ttlHours: 24,
      nowMs: now + 4000,
    });
    expect(revokeAll.ok).toBe(true);
    expect(await getValidSiteAccessSession(db, goodRotate.newSession!.token, now + 5000)).toBeNull();
  });
});
