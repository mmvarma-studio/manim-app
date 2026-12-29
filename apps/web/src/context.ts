import type { Context as ApiContext } from "@manim-app/api/context";
import {
  getClientIpHash,
  isSecureRequest,
  verifySameOriginCsrf,
} from "@manim-app/auth/site-access";
import type { Database } from "@manim-app/db";
import { rendererConfig } from "@manim-app/db/schema/renderer-config";
import { eq } from "drizzle-orm";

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

export function getRendererConfig(): ApiContext["renderer"] {
  const envAny = ENV as unknown as {
    MANIM_SERVICE_URL?: string;
    MANIM_SERVICE_API_KEY?: string;
    RENDERER_URL?: string;
    RENDERER_API_KEY?: string;
    RENDER_BACKEND?: string;
    RENDER_QUEUE?: { send: (body: { jobId: string; enqueuedAt?: number }) => Promise<void> };
  };
  const rawBackend = envAny.RENDER_BACKEND?.trim();
  const backend = rawBackend === "cloudflare_containers" ? "cloudflare_containers" : "local";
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
  };
}

export async function resolveRendererConfig(db: Database): Promise<ApiContext["renderer"]> {
  const base = getRendererConfig();
  if (base.backend !== "local") {
    return base;
  }
  try {
    const [row] = await db
      .select({ url: rendererConfig.url })
      .from(rendererConfig)
      .where(eq(rendererConfig.id, "default"))
      .limit(1);
    const dynamicUrl = row?.url?.trim();
    if (dynamicUrl) {
      return {
        ...base,
        baseUrl: dynamicUrl,
      };
    }
  } catch {
    // Fall back to static env URL if table is not yet initialized.
  }
  return base;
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
    renderer: await resolveRendererConfig(db),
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
