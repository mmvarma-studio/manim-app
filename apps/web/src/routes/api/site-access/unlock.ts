import {
  INCORRECT_PASSWORD_MESSAGE,
  LOCKED_OUT_MESSAGE,
  MAX_SITE_PASSWORD_LENGTH,
  NOT_CONFIGURED_MESSAGE,
  buildSessionCookie,
  checkAttemptLockout,
  clearFailedAttempts,
  createSiteAccessSession,
  ensureSiteAccessConfig,
  getClientIpHash,
  isSecureRequest,
  jsonNoStore,
  recordFailedAttempt,
  sanitizeRedirectPath,
  verifySameOriginCsrf,
  verifySitePassword,
} from "@manim-app/auth/site-access";
import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

import {
  getAllowedOrigins,
  getDb,
  getSiteAccessEnv,
  getSiteAccessTtlHours,
} from "../../../services";

const UnlockBodySchema = z.object({
  password: z.string().min(1, "Password is required").max(MAX_SITE_PASSWORD_LENGTH),
  redirect: z.string().max(1024).optional().nullable(),
});

export const Route = createFileRoute("/api/site-access/unlock")({
  server: {
    handlers: {
      POST: async ({ request }) => {
        if (!verifySameOriginCsrf(request, getAllowedOrigins(request))) {
          return jsonNoStore(
            { error: "Cross-origin request rejected", code: "CSRF_REJECTED" },
            { status: 403 },
          );
        }

        let rawBody: unknown;
        try {
          rawBody = await request.json();
        } catch {
          return jsonNoStore(
            { error: "Invalid request payload", code: "BAD_REQUEST" },
            { status: 400 },
          );
        }

        const parsed = UnlockBodySchema.safeParse(rawBody);
        if (!parsed.success) {
          return jsonNoStore(
            { error: INCORRECT_PASSWORD_MESSAGE, code: "INVALID_INPUT" },
            { status: 400 },
          );
        }

        const db = await getDb();
        const siteEnv = getSiteAccessEnv();
        const config = await ensureSiteAccessConfig(db, siteEnv);
        if (!config) {
          return jsonNoStore(
            { error: NOT_CONFIGURED_MESSAGE, code: "NOT_CONFIGURED" },
            { status: 503 },
          );
        }

        const ipHash = await getClientIpHash(request, siteEnv.BETTER_AUTH_SECRET ?? "");
        const lockout = await checkAttemptLockout(db, ipHash);
        if (lockout.locked) {
          return jsonNoStore(
            {
              error: LOCKED_OUT_MESSAGE,
              code: "LOCKED_OUT",
              locked: true,
              lockedUntil: lockout.lockedUntil?.toISOString() ?? null,
              retryAfterSec: lockout.retryAfterSec,
              remainingAttempts: 0,
            },
            {
              status: 429,
              headers: { "Retry-After": String(lockout.retryAfterSec) },
            },
          );
        }

        const valid = await verifySitePassword(parsed.data.password, config.passwordHash);
        if (!valid) {
          const updated = await recordFailedAttempt(db, ipHash);
          if (updated.locked) {
            return jsonNoStore(
              {
                error: LOCKED_OUT_MESSAGE,
                code: "LOCKED_OUT",
                locked: true,
                lockedUntil: updated.lockedUntil?.toISOString() ?? null,
                retryAfterSec: updated.retryAfterSec,
                remainingAttempts: 0,
              },
              {
                status: 429,
                headers: { "Retry-After": String(updated.retryAfterSec) },
              },
            );
          }

          return jsonNoStore(
            {
              error: INCORRECT_PASSWORD_MESSAGE,
              code: "INVALID_PASSWORD",
              locked: false,
              remainingAttempts: updated.remainingAttempts,
            },
            { status: 401 },
          );
        }

        await clearFailedAttempts(db, ipHash);

        const session = await createSiteAccessSession(db, config, {
          ipHash,
          userAgent: request.headers.get("user-agent"),
          ttlHours: getSiteAccessTtlHours(),
        });

        const secure = isSecureRequest(request, siteEnv.NODE_ENV);
        const cookie = buildSessionCookie(session.token, {
          maxAgeSec: session.maxAgeSec,
          secure,
          sessionOnly: true,
        });

        return jsonNoStore(
          {
            ok: true,
            redirectTo: sanitizeRedirectPath(parsed.data.redirect),
          },
          {
            status: 200,
            headers: {
              "Set-Cookie": cookie,
            },
          },
        );
      },
    },
  },
});
