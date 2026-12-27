import type { Context as ApiContext } from "@manim-app/api/context";
import {
  getClientIpHash,
  isSecureRequest,
  verifySameOriginCsrf,
} from "@manim-app/auth/site-access";

import { ENV } from "./env.server";
import {
  createAuth,
  getAllowedOrigins,
  getDb,
  getSiteAccessEnv,
  getSiteAccessSessionFromRequest,
  getSiteAccessTtlHours,
  isCurrentUserSiteAdmin,
} from "./services";

export function getRendererConfig(request?: Request): ApiContext["renderer"] {
  const envAny = ENV as unknown as {
    MANIM_SERVICE_URL?: string;
    MANIM_SERVICE_API_KEY?: string;
    RENDERER_URL?: string;
    RENDERER_API_KEY?: string;
    RENDER_BACKEND?: string;
    GITHUB_REPO?: string;
    GITHUB_WORKFLOW_FILE?: string;
    GITHUB_REF?: string;
    GITHUB_TOKEN?: string;
    RENDER_WEBHOOK_SECRET?: string;
    BETTER_AUTH_URL?: string;
    RENDER_QUEUE?: { send: (body: { jobId: string; enqueuedAt?: number }) => Promise<void> };
  };
  const rawBackend = envAny.RENDER_BACKEND?.trim();
  const backend =
    rawBackend === "cloudflare_containers"
      ? "cloudflare_containers"
      : rawBackend === "github_actions"
        ? "github_actions"
        : rawBackend === "browser"
          ? "browser"
          : "local";
  let origin = envAny.BETTER_AUTH_URL?.trim().replace(/\/+$/, "") || "";
  if (!origin && request) {
    try {
      origin = new URL(request.url).origin;
    } catch {
      origin = "";
    }
  }
  return {
    backend,
    baseUrl:
      envAny.MANIM_SERVICE_URL?.trim() ||
      envAny.RENDERER_URL?.trim() ||
      "http://127.0.0.1:8000",
    apiKey:
      envAny.MANIM_SERVICE_API_KEY?.trim() ||
      envAny.RENDERER_API_KEY?.trim() ||
      undefined,
    renderQueue: envAny.RENDER_QUEUE,
    github:
      backend === "github_actions"
        ? {
            repo: envAny.GITHUB_REPO?.trim() ?? "",
            workflowFile: envAny.GITHUB_WORKFLOW_FILE?.trim() || "render-manim.yml",
            ref: envAny.GITHUB_REF?.trim() || "master",
            token: envAny.GITHUB_TOKEN?.trim() ?? "",
            webhookSecret: envAny.RENDER_WEBHOOK_SECRET?.trim() ?? "",
            callbackUrl: origin ? `${origin}/api/render-webhook` : "",
          }
        : undefined,
  };
}

export async function createContext({
  req,
  setCookie,
}: {
  req: Request;
  setCookie?: (cookie: string) => void;
}): Promise<ApiContext> {
  const db = await getDb();
  const siteAccessEnv = getSiteAccessEnv();
  const gateSession = await getSiteAccessSessionFromRequest(req, db);
  const ipHash = await getClientIpHash(req, siteAccessEnv.BETTER_AUTH_SECRET ?? "");
  const csrfValid = verifySameOriginCsrf(req, getAllowedOrigins(req));
  const secureCookie = isSecureRequest(req, siteAccessEnv.NODE_ENV);
  const session = gateSession
    ? await (
        await createAuth(db)
      ).api.getSession({
        headers: req.headers,
      })
    : null;

  return {
    db,
    session,
    renderer: getRendererConfig(req),
    siteAccess: {
      valid: Boolean(gateSession),
      sessionId: gateSession?.id ?? null,
      passwordVersion: gateSession?.passwordVersion ?? null,
      ipHash,
      userAgent: req.headers.get("user-agent"),
      isAdmin: Boolean(session && isCurrentUserSiteAdmin(session.user.email)),
      ttlHours: getSiteAccessTtlHours(),
      secureCookie,
      csrfValid,
    },
    setCookie,
  };
}

export type Context = Awaited<ReturnType<typeof createContext>>;
