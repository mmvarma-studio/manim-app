import {
  applySecurityHeaders,
  buildClearSessionCookie,
  ensureSiteAccessConfig,
  getSiteAccessCookieToken,
  getValidSiteAccessSession,
  isExemptPath,
  isHtmlNavigationRequest,
  isSecureRequest,
  jsonNoStore,
  sanitizeRedirectPath,
} from "@manim-app/auth/site-access";
import { createMiddleware, createStart } from "@tanstack/react-start";

import { getDb, getSiteAccessEnv } from "./services";

const siteAccessMiddleware = createMiddleware().server(async ({ next, request }) => {
  const url = new URL(request.url);
  const pathname = url.pathname;

  if (isExemptPath(pathname)) {
    const result = await next();
    if (pathname === "/unlock" || pathname === "/unlock/" || pathname.startsWith("/api/site-access/")) {
      applySecurityHeaders(result.response.headers);
    }
    return result;
  }

  const db = await getDb();
  const siteEnv = getSiteAccessEnv();
  // Seed initial password hash once from server env on first request (fail closed if unconfigured).
  await ensureSiteAccessConfig(db, siteEnv);

  const token = getSiteAccessCookieToken(request);
  const validSession = await getValidSiteAccessSession(db, token);

  if (!validSession) {
    const secure = isSecureRequest(request, siteEnv.NODE_ENV);
    if (isHtmlNavigationRequest(request, pathname)) {
      const target = sanitizeRedirectPath(`${pathname}${url.search}`);
      const location = target === "/" ? "/unlock" : `/unlock?redirect=${encodeURIComponent(target)}`;
      const headers = new Headers();
      headers.set("Location", location);
      applySecurityHeaders(headers);
      if (token) {
        headers.append("Set-Cookie", buildClearSessionCookie(secure));
      }
      return new Response(null, { status: 302, headers });
    }

    const res = jsonNoStore(
      { error: "Website access locked", code: "SITE_LOCKED" },
      { status: 401 },
    );
    if (token) {
      res.headers.append("Set-Cookie", buildClearSessionCookie(secure));
    }
    return res;
  }

  const result = await next();
  result.response.headers.set("Cache-Control", "no-store, max-age=0");
  result.response.headers.set("Pragma", "no-cache");
  result.response.headers.set("X-Content-Type-Options", "nosniff");
  result.response.headers.set("Referrer-Policy", "same-origin");
  return result;
});

export const startInstance = createStart(() => ({
  requestMiddleware: [siteAccessMiddleware],
}));
