import { buildRendererVideoUrl } from "@manim-app/api/renderer-client";
import { ensureGuestStudioUser, jsonNoStore } from "@manim-app/auth/site-access";
import { animationJob } from "@manim-app/db/schema/jobs";
import { createFileRoute } from "@tanstack/react-router";
import { and, eq } from "drizzle-orm";

import { resolveRendererConfig } from "../../../context";
import {
  createAuth,
  getDb,
  getSiteAccessSessionFromRequest,
  getVideosBucket,
} from "../../../services";

function safeFilename(title: string, id: string): string {
  const slug = title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 48);
  return `${slug || id}.mp4`;
}

export const Route = createFileRoute("/api/videos/$id")({
  server: {
    handlers: {
      GET: async ({ request, params }) => {
        const db = await getDb();
        const gateSession = await getSiteAccessSessionFromRequest(request, db);
        if (!gateSession) {
          return jsonNoStore(
            { error: "Website access locked", code: "SITE_LOCKED" },
            { status: 401 },
          );
        }

        const auth = await createAuth(db);
        const session = await auth.api.getSession({ headers: request.headers });
        const ownerId = session?.user.id ?? (await ensureGuestStudioUser(db));

        const [job] = await db
          .select()
          .from(animationJob)
          .where(and(eq(animationJob.id, params.id), eq(animationJob.userId, ownerId)))
          .limit(1);

        if (!job) {
          return new Response("Video not found", { status: 404 });
        }

        const url = new URL(request.url);
        const sceneId = url.searchParams.get("scene");
        const isDownload = url.searchParams.get("download") === "1";
        const filename = safeFilename(sceneId ? `${job.title}-${sceneId}` : job.title, job.id);
        const range = request.headers.get("range");

        // Serve directly from Cloudflare R2 when bound (production).
        const bucket = getVideosBucket();
        if (bucket && !sceneId) {
          const r2Key = `${job.id}.mp4`;
          let rangeOpts: R2Range | undefined;
          if (range) {
            const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
            if (m) {
              const start = m[1] ? Number.parseInt(m[1], 10) : undefined;
              const end = m[2] ? Number.parseInt(m[2], 10) : undefined;
              if (start !== undefined && end !== undefined && end >= start) {
                rangeOpts = { offset: start, length: end - start + 1 };
              } else if (start !== undefined) {
                rangeOpts = { offset: start };
              } else if (end !== undefined) {
                rangeOpts = { suffix: end };
              }
            }
          }

          const obj = await bucket.get(r2Key, rangeOpts ? { range: rangeOpts } : undefined);
          if (obj) {
            const r2Headers = new Headers();
            r2Headers.set("Content-Type", "video/mp4");
            r2Headers.set(
              "Content-Disposition",
              isDownload ? `attachment; filename="${filename}"` : `inline; filename="${filename}"`,
            );
            r2Headers.set("Cache-Control", "private, max-age=3600");
            r2Headers.set("Accept-Ranges", "bytes");

            if (rangeOpts && obj.range && "offset" in obj.range && "length" in obj.range) {
              const offset = obj.range.offset ?? 0;
              const length = obj.range.length ?? obj.size;
              r2Headers.set("Content-Length", String(length));
              r2Headers.set("Content-Range", `bytes ${offset}-${offset + length - 1}/${obj.size}`);
              return new Response(obj.body, { status: 206, headers: r2Headers });
            }

            r2Headers.set("Content-Length", String(obj.size));
            return new Response(obj.body, { status: 200, headers: r2Headers });
          }
        }

        const renderer = await resolveRendererConfig(db);
        const headers: Record<string, string> = {};
        if (renderer.apiKey) {
          headers["X-Renderer-Api-Key"] = renderer.apiKey;
        }
        if (range) {
          headers["Range"] = range;
        }

        const upstream = await fetch(buildRendererVideoUrl(renderer, job.id, sceneId), {
          method: "GET",
          headers,
        });

        if (!upstream.ok) {
          return new Response("Video not available from renderer", { status: upstream.status });
        }

        const responseHeaders = new Headers();
        responseHeaders.set("Content-Type", "video/mp4");
        responseHeaders.set(
          "Content-Disposition",
          isDownload ? `attachment; filename="${filename}"` : `inline; filename="${filename}"`,
        );
        responseHeaders.set("Cache-Control", "private, no-store");
        const contentLength = upstream.headers.get("content-length");
        if (contentLength) {
          responseHeaders.set("Content-Length", contentLength);
        }
        const contentRange = upstream.headers.get("content-range");
        if (contentRange) {
          responseHeaders.set("Content-Range", contentRange);
        }
        responseHeaders.set("Accept-Ranges", "bytes");

        return new Response(upstream.body, {
          status: upstream.status,
          headers: responseHeaders,
        });
      },
    },
  },
});
