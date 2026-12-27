import { jsonNoStore, verifySameOriginCsrf } from "@manim-app/auth/site-access";
import { createFileRoute } from "@tanstack/react-router";

import {
  createAuth,
  getAllowedOrigins,
  getSiteAccessSessionFromRequest,
} from "../../../services";

async function handleAuthRequest(request: Request) {
  const gateSession = await getSiteAccessSessionFromRequest(request);
  if (!gateSession) {
    return jsonNoStore(
      { error: "Website access locked", code: "SITE_LOCKED" },
      { status: 401 },
    );
  }
  if (!verifySameOriginCsrf(request, getAllowedOrigins(request))) {
    return jsonNoStore(
      { error: "Cross-origin request rejected", code: "CSRF_REJECTED" },
      { status: 403 },
    );
  }
  const auth = await createAuth();
  return auth.handler(request);
}

export const Route = createFileRoute("/api/auth/$")({
  server: {
    handlers: {
      GET: ({ request }) => handleAuthRequest(request),
      POST: ({ request }) => handleAuthRequest(request),
    },
  },
});
