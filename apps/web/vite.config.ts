import path from "node:path";

import tailwindcss from "@tailwindcss/vite";
import { tanstackStart } from "@tanstack/react-start/plugin/vite";
import viteReact from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite-plus";

const SERVER_ONLY_DEV_ENV_KEYS = [
  "BETTER_AUTH_URL",
  "BETTER_AUTH_SECRET",
  "MANIM_SERVICE_URL",
  "MANIM_SERVICE_API_KEY",
  "RENDERER_URL",
  "RENDERER_API_KEY",
  "SITE_ACCESS_PASSWORD",
  "SITE_ACCESS_PASSWORD_HASH",
  "SITE_ADMIN_EMAILS",
  "SITE_ACCESS_SESSION_TTL_HOURS",
  "LOCAL_SQLITE_URL",
  "RENDER_BACKEND",
  "GITHUB_REPO",
  "GITHUB_WORKFLOW_FILE",
  "GITHUB_REF",
  "GITHUB_TOKEN",
  "RENDER_WEBHOOK_SECRET",
] as const;

export default defineConfig(({ command, mode }) => {
  if (command === "serve") {
    const fileEnv = loadEnv(mode, __dirname, "");
    for (const key of SERVER_ONLY_DEV_ENV_KEYS) {
      if (!process.env[key] && fileEnv[key]) {
        process.env[key] = fileEnv[key];
      }
    }
  }

  return {
    server: {
      port: 3001,
    },
    build: {
      rollupOptions: {
        external: [
          // resolved by workerd at runtime; node builds cannot bundle it
          "cloudflare:workers",
        ],
      },
    },
    resolve: {
      tsconfigPaths: true,
      alias:
        command === "serve"
          ? {
              "cloudflare:workers": path.resolve(__dirname, "./src/lib/cloudflare-workers-mock.ts"),
            }
          : undefined,
    },
    plugins: [tailwindcss(), tanstackStart(), viteReact()],
  };
});
