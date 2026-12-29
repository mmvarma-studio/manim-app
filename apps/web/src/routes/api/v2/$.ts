import { createFileRoute } from "@tanstack/react-router";

import { getRendererConfig } from "../../../context";
import { getVideosBucket } from "../../../services";

/**
 * Serves rendered v2 outputs (MP4/WebM/GIF/thumbnails/subtitles) from R2 in cloud mode
 * or proxies cleanly to the local Python renderer in dev/desktop mode.
 */
async function handleV2Proxy(splat: string): Promise<Response> {
  const safePath = splat.replace(/^\/+/, "");
  if (!safePath || safePath.includes("..") || safePath.includes("\\")) {
    return new Response("Invalid path", { status: 400 });
  }

  // Try R2 first for completed cloud jobs (jobs/<jobId>/video|thumbnail|subtitles)
  const bucket = getVideosBucket();
  if (bucket && safePath.startsWith("jobs/")) {
    const parts = safePath.split("/");
    const jobId = parts[1];
    const kind = parts[2];
    const keyMap: Record<string, string> = {
      video: `v2/${jobId}/${jobId}.mp4`,
      thumbnail: `v2/${jobId}/thumbnail.png`,
      subtitles: `v2/${jobId}/subtitles.vtt`,
    };
    const key = kind ? keyMap[kind] : undefined;
    if (key) {
      const obj = await bucket.get(key);
      if (obj) {
        return new Response(obj.body, {
          status: 200,
          headers: {
            "Content-Type": obj.httpMetadata?.contentType ?? "application/octet-stream",
            "Cache-Control": "private, max-age=3600",
          },
        });
      }
    }
  }

  const cfg = getRendererConfig();
  const base = cfg.baseUrl.replace(/\/+$/, "");
  const headers: Record<string, string> = {};
  if (cfg.apiKey?.trim()) {
    headers["X-Renderer-Api-Key"] = cfg.apiKey.trim();
  }
  const upstream = await fetch(`${base}/api/v2/${safePath}`, { headers });
  return new Response(upstream.body, {
    status: upstream.status,
    headers: {
      "Content-Type": upstream.headers.get("content-type") ?? "application/octet-stream",
    },
  });
}

export const Route = createFileRoute("/api/v2/$")({
  server: {
    handlers: {
      GET: ({ params }) => handleV2Proxy(params._splat ?? ""),
    },
  },
});
