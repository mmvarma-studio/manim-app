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

export const renderDlq = Cloudflare.Queues.Queue("render-dlq", {
  messageRetentionPeriod: 14 * 24 * 60 * 60,
});

export const renderQueue = Cloudflare.Queues.Queue("render-queue", {
  messageRetentionPeriod: 24 * 60 * 60,
});

const containerImage = (process.env.MANIM_CONTAINER_IMAGE ?? "").trim();
const containerInstanceType = (process.env.CONTAINER_INSTANCE_TYPE ?? "standard-2").trim() as
  | "standard-1"
  | "standard-2"
  | "standard-3"
  | "standard-4";
const maxContainers = (process.env.MAX_CONTAINERS ?? "3").trim();
const containerInactivityMs = (process.env.CONTAINER_INACTIVITY_MS ?? "120000").trim();
const renderTimeoutMs = (process.env.RENDER_TIMEOUT_MS ?? "300000").trim();

export const web = Cloudflare.Website.Vite("web", {
  rootDir: "../../apps/web",
  compatibility: {
    flags: ["nodejs_compat", "global_fetch_strictly_public"],
  },
  observability: {
    enabled: true,
    logs: { enabled: true, invocationLogs: true },
    traces: { enabled: true },
  },
  env: {
    DB: db,
    VIDEOS_BUCKET: videosBucket,
    RENDER_QUEUE: renderQueue,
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

    if (!containerImage) {
      return {
        web: webWorker.url,
        cloudflareContainers: "disabled (set MANIM_CONTAINER_IMAGE to enable)",
      };
    }

    const dlq = yield* renderDlq;
    const queue = yield* renderQueue;

    const manimContainer = Cloudflare.Container("ManimRenderer", {
      schedulingPolicy: "durable_object",
      image: containerImage,
      observability: { logs: { enabled: true } },
    });

    const rendererWorker = yield* Cloudflare.Worker("renderer-worker", {
      main: "../../apps/renderer-worker/src/index.ts",
      compatibility: {
        flags: ["nodejs_compat"],
      },
      observability: {
        enabled: true,
        logs: { enabled: true, invocationLogs: true },
        traces: { enabled: true },
      },
      env: {
        DB: db,
        VIDEOS_BUCKET: videosBucket,
        MANIM_RENDERER_DO: Cloudflare.DurableObject("ManimRendererDO", {
          containers: [manimContainer],
        }),
        RENDER_INTERNAL_API_KEY: Config.Redacted("MANIM_SERVICE_API_KEY").pipe(
          Config.withDefault(Redacted.make("")),
        ),
        MAX_CONTAINERS: maxContainers,
        CONTAINER_INSTANCE_TYPE: containerInstanceType,
        CONTAINER_INACTIVITY_MS: containerInactivityMs,
        RENDER_TIMEOUT_MS: renderTimeoutMs,
        RENDER_DLQ_NAME: dlq.queueName,
      },
    });

    yield* Cloudflare.Queues.Consumer("render-consumer", {
      queueId: queue.queueId,
      scriptName: rendererWorker.workerName,
      deadLetterQueue: dlq.queueName,
      settings: {
        batchSize: 1,
        maxConcurrency: Math.max(1, Number(maxContainers) || 3),
        maxRetries: 2,
        retryDelay: 15,
      },
    });

    yield* Cloudflare.Queues.Consumer("render-dlq-consumer", {
      queueId: dlq.queueId,
      scriptName: rendererWorker.workerName,
      settings: {
        batchSize: 1,
        maxConcurrency: 1,
        maxRetries: 1,
      },
    });

    return {
      web: webWorker.url,
      rendererWorker: rendererWorker.workerName,
      renderQueue: queue.queueName,
      renderDlq: dlq.queueName,
      containerImage,
      cloudflareContainers: "enabled",
    };
  }),
);
