import type { Session } from "@manim-app/auth";
import type { Database } from "@manim-app/db";

import type { RendererConfig } from "./renderer-client";

export type SiteAccessContext = {
  valid: boolean;
  sessionId: string | null;
  passwordVersion: number | null;
  ipHash: string;
  userAgent: string | null;
  isAdmin: boolean;
  ttlHours: number;
  secureCookie: boolean;
  csrfValid: boolean;
};

export type Context = {
  session: Session | null;
  db: Database;
  renderer: RendererConfig;
  siteAccess: SiteAccessContext;
  setCookie?: (cookie: string) => void;
};
