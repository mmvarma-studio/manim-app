import { appRouter } from "@manim-app/api/routers/index";
import { jsonNoStore, verifySameOriginCsrf } from "@manim-app/auth/site-access";
import { createFileRoute } from "@tanstack/react-router";
import { fetchRequestHandler } from "@trpc/server/adapters/fetch";

import { createContext } from "../../../context";
import { getAllowedOrigins, getSiteAccessSessionFromRequest } from "../../../services";

async function handler({ request }: { request: Request }) {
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

  const pendingCookies: string[] = [];
  const response = await fetchRequestHandler({
    req: request,
    router: appRouter,
    createContext: ({ req }) =>
      createContext({
        req,
        setCookie: (cookie) => {
          pendingCookies.push(cookie);
        },
      }),
    endpoint: "/api/trpc",
  });

  if (pendingCookies.length === 0) {
    return response;
  }

  const headers = new Headers(response.headers);
  for (const cookie of pendingCookies) {
    headers.append("Set-Cookie", cookie);
  }
  headers.set("Cache-Control", "no-store, max-age=0");
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

export const Route = createFileRoute("/api/trpc/$")({
  server: {
    handlers: {
      GET: handler,
      POST: handler,
    },
  },
});
