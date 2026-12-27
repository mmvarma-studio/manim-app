import * as Cloudflare from "@alchemy.run/cloudflare";
import * as Alchemy from "alchemy";
import * as Config from "effect/Config";
import * as Effect from "effect/Effect";
import * as Redacted from "effect/Redacted";
import "varlock/auto-load";

export const db = Cloudflare.D1.Database("database", {
  migrations: "../../packages/db/src/migrations",
});

export const videosBucket = Cloudflare.R2.Bucket("videos");

export const web = Cloudflare.Website.Vite("web", {
  rootDir: "../../apps/web",
  compatibility: {
    flags: ["nodejs_compat", "global_fetch_strictly_public"],
  },
  env: {
    DB: db,
    VIDEOS_BUCKET: videosBucket,
    BETTER_AUTH_SECRET: Config.Redacted("BETTER_AUTH_SECRET"),
    BETTER_AUTH_URL: Cloudflare.Worker.URL,
    RENDER_BACKEND: process.env.RENDER_BACKEND ?? "browser",
    GITHUB_REPO: process.env.GITHUB_REPO ?? "",
    GITHUB_WORKFLOW_FILE: process.env.GITHUB_WORKFLOW_FILE ?? "render-manim.yml",
    GITHUB_REF: process.env.GITHUB_REF ?? "master",
    GITHUB_TOKEN: Config.Redacted("GITHUB_TOKEN").pipe(
      Config.withDefault(Redacted.make("")),
    ),
    RENDER_WEBHOOK_SECRET: Config.Redacted("RENDER_WEBHOOK_SECRET").pipe(
      Config.withDefault(Redacted.make("")),
    ),
    MANIM_SERVICE_URL:
      process.env.MANIM_SERVICE_URL ?? process.env.RENDERER_URL ?? "http://127.0.0.1:8000",
    MANIM_SERVICE_API_KEY:
      process.env.MANIM_SERVICE_API_KEY ?? process.env.RENDERER_API_KEY ?? "",
    RENDERER_URL: process.env.RENDERER_URL ?? "http://127.0.0.1:8000",
    RENDERER_API_KEY: process.env.RENDERER_API_KEY ?? "",
    SITE_ACCESS_PASSWORD: Config.Redacted("SITE_ACCESS_PASSWORD").pipe(
      Config.withDefault(Redacted.make("")),
    ),
    SITE_ACCESS_PASSWORD_HASH: Config.Redacted("SITE_ACCESS_PASSWORD_HASH").pipe(
      Config.withDefault(Redacted.make("")),
    ),
    SITE_ADMIN_EMAILS: process.env.SITE_ADMIN_EMAILS ?? "",
    SITE_ACCESS_SESSION_TTL_HOURS: process.env.SITE_ACCESS_SESSION_TTL_HOURS ?? "24",
  },
  dev: {
    port: 3001,
  },
});

export type WebEnv = Cloudflare.InferEnv<typeof web>;

export default Alchemy.Stack(
  "manim-app",
  {
    providers: Cloudflare.providers(),
    state: Cloudflare.state(),
  },
  Effect.gen(function* () {
    const webWorker = yield* web;

    return {
      web: webWorker.url,
    };
  }),
);
