import {
  buildClearSessionCookie,
  getSiteAccessCookieToken,
  isSecureRequest,
  jsonNoStore,
  revokeSiteAccessSessionByToken,
  verifySameOriginCsrf,
} from "@manim-app/auth/site-access";
import { createFileRoute } from "@tanstack/react-router";

import { getAllowedOrigins, getDb, getSiteAccessEnv } from "../../../services";

export const Route = createFileRoute("/api/site-access/logout")({
  server: {
    handlers: {
      POST: async ({ request }) => {
        if (!verifySameOriginCsrf(request, getAllowedOrigins(request))) {
          return jsonNoStore(
            { error: "Cross-origin request rejected", code: "CSRF_REJECTED" },
            { status: 403 },
          );
        }

        const db = await getDb();
        const token = getSiteAccessCookieToken(request);
        await revokeSiteAccessSessionByToken(db, token);

        const secure = isSecureRequest(request, getSiteAccessEnv().NODE_ENV);
        return jsonNoStore(
          { ok: true },
          {
            status: 200,
            headers: {
              "Set-Cookie": buildClearSessionCookie(secure),
            },
          },
        );
      },
    },
  },
});
