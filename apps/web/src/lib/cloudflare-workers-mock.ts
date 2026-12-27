// Local Vite dev shim for "cloudflare:workers" (never bundled in production builds).
const serviceUrl =
  process.env.MANIM_SERVICE_URL ?? process.env.RENDERER_URL ?? "http://127.0.0.1:8000";
const serviceApiKey =
  process.env.MANIM_SERVICE_API_KEY ?? process.env.RENDERER_API_KEY ?? "";

export const env = {
  DB: undefined,
  VIDEOS_BUCKET: undefined,
  RENDER_QUEUE: undefined,
  NODE_ENV: process.env.NODE_ENV ?? "development",
  BETTER_AUTH_URL: process.env.BETTER_AUTH_URL ?? "http://localhost:3001",
  BETTER_AUTH_SECRET:
    process.env.BETTER_AUTH_SECRET ?? "local-dev-secret-change-me-in-production-123456",
  RENDER_BACKEND: process.env.RENDER_BACKEND ?? "local",
  MANIM_SERVICE_URL: serviceUrl,
  MANIM_SERVICE_API_KEY: serviceApiKey,
  RENDERER_URL: serviceUrl,
  RENDERER_API_KEY: serviceApiKey,
  SITE_ACCESS_PASSWORD: process.env.SITE_ACCESS_PASSWORD ?? "",
  SITE_ACCESS_PASSWORD_HASH: process.env.SITE_ACCESS_PASSWORD_HASH ?? "",
  SITE_ADMIN_EMAILS: process.env.SITE_ADMIN_EMAILS ?? "",
  SITE_ACCESS_SESSION_TTL_HOURS: process.env.SITE_ACCESS_SESSION_TTL_HOURS ?? "24",
};
