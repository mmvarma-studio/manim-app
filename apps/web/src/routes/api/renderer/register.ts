import { jsonNoStore } from "@manim-app/auth/site-access";
import { rendererConfig } from "@manim-app/db/schema/renderer-config";
import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

import { getRendererConfig } from "../../../context";
import { getDb } from "../../../services";

const RegisterBodySchema = z.object({
  url: z.string().trim().min(1).max(256),
});

const encoder = new TextEncoder();

function timingSafeEqualString(a: string, b: string): boolean {
  const bufA = encoder.encode(a);
  const bufB = encoder.encode(b);
  const maxLen = Math.max(bufA.length, bufB.length);
  let diff = bufA.length ^ bufB.length;
  for (let i = 0; i < maxLen; i += 1) {
    diff |= (bufA[i] ?? 0) ^ (bufB[i] ?? 0);
  }
  return diff === 0;
}

function isDisallowedHostname(hostname: string): boolean {
  const h = hostname.toLowerCase();
  if (
    h === "localhost" ||
    h.endsWith(".localhost") ||
    h.endsWith(".local") ||
    h === "0.0.0.0" ||
    h === "::1" ||
    h === "[::1]"
  ) {
    return true;
  }
  if (/^127\./.test(h) || /^10\./.test(h) || /^192\.168\./.test(h)) {
    return true;
  }
  if (/^172\.(1[6-9]|2\d|3[0-1])\./.test(h)) {
    return true;
  }
  if (/^169\.254\./.test(h)) {
    return true;
  }
  return false;
}

function validateTunnelOrigin(rawUrl: string): string | null {
  let parsed: URL;
  try {
    parsed = new URL(rawUrl);
  } catch {
    return null;
  }
  if (parsed.protocol !== "https:") {
    return null;
  }
  if (parsed.username || parsed.password || parsed.search || parsed.hash) {
    return null;
  }
  if (parsed.pathname !== "/" && parsed.pathname !== "") {
    return null;
  }
  if (!parsed.hostname || isDisallowedHostname(parsed.hostname)) {
    return null;
  }
  return parsed.origin;
}

export const Route = createFileRoute("/api/renderer/register")({
  server: {
    handlers: {
      POST: async ({ request }) => {
        const expectedKey = (getRendererConfig().apiKey ?? "").trim();
        if (!expectedKey) {
          return jsonNoStore(
            { error: "Renderer API key is not configured on this Worker." },
            { status: 503 },
          );
        }

        const providedKey = (
          request.headers.get("x-manim-api-key") ??
          request.headers.get("x-renderer-api-key") ??
          ""
        ).trim();

        if (!providedKey || !timingSafeEqualString(providedKey, expectedKey)) {
          return jsonNoStore({ error: "Unauthorized" }, { status: 401 });
        }

        let body: unknown;
        try {
          body = await request.json();
        } catch {
          return jsonNoStore({ error: "Invalid JSON payload" }, { status: 400 });
        }

        const parsed = RegisterBodySchema.safeParse(body);
        if (!parsed.success) {
          return jsonNoStore({ error: "Missing or invalid url field" }, { status: 400 });
        }

        const origin = validateTunnelOrigin(parsed.data.url);
        if (!origin) {
          return jsonNoStore(
            { error: "url must be a public https:// origin without path, query, or credentials" },
            { status: 400 },
          );
        }

        const db = await getDb();
        const now = new Date();
        await db
          .insert(rendererConfig)
          .values({
            id: "default",
            url: origin,
            updatedAt: now,
          })
          .onConflictDoUpdate({
            target: rendererConfig.id,
            set: {
              url: origin,
              updatedAt: now,
            },
          });

        return jsonNoStore({
          ok: true,
          url: origin,
          updatedAt: now.toISOString(),
        });
      },
    },
  },
});
