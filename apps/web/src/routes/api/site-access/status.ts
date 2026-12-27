import {
  checkAttemptLockout,
  ensureSiteAccessConfig,
  getClientIpHash,
  getSiteAccessCookieToken,
  getValidSiteAccessSession,
  jsonNoStore,
} from "@manim-app/auth/site-access";
import { createFileRoute } from "@tanstack/react-router";

import { getDb, getSiteAccessEnv } from "../../../services";

export const Route = createFileRoute("/api/site-access/status")({
  server: {
    handlers: {
      GET: async ({ request }) => {
        const db = await getDb();
        const siteEnv = getSiteAccessEnv();
        const config = await ensureSiteAccessConfig(db, siteEnv);
        const token = getSiteAccessCookieToken(request);
        const session = await getValidSiteAccessSession(db, token);
        const ipHash = await getClientIpHash(request, siteEnv.BETTER_AUTH_SECRET ?? "");
        const lockout = await checkAttemptLockout(db, ipHash);

        return jsonNoStore({
          unlocked: Boolean(session),
          configured: Boolean(config),
          locked: lockout.locked,
          lockedUntil: lockout.lockedUntil ? lockout.lockedUntil.toISOString() : null,
          retryAfterSec: lockout.retryAfterSec,
          remainingAttempts: lockout.remainingAttempts,
        });
      },
    },
  },
});
