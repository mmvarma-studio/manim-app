import type { JobStatus, SceneIR } from "@manim-app/scene-engine";

export type RendererBackend = "local" | "cloudflare_containers";

export type RenderQueueProducer = {
  send: (body: { jobId: string; enqueuedAt?: number }) => Promise<void>;
};

export function getMissingRendererConfigKeys(cfg: RendererConfig): string[] {
  if (cfg.backend === "cloudflare_containers") {
    return cfg.renderQueue ? [] : ["RENDER_QUEUE"];
  }
  return [];
}

export type RendererConfig = {
  backend: RendererBackend;
  baseUrl: string;
  apiKey?: string;
  renderQueue?: RenderQueueProducer;
};

export type RendererHealth = {
  status: string;
  service: string;
  latexAvailable: boolean;
  ffmpegAvailable: boolean;
  ffprobeAvailable: boolean;
  activeRenders: number;
  queuedRenders: number;
  maxConcurrentRenders: number;
  totalJobs: number;
};

export type RendererJobState = {
  jobId: string;
  status: JobStatus | string;
  progress: number;
  title: string;
  prompt: string;
  category?: string;
  preset?: string;
  width: number;
  height: number;
  fps: number;
  createdAt: string;
  updatedAt: string;
  startedAt?: string | null;
  completedAt: string | null;
  durationSec: number | null;
  sizeBytes: number | null;
  error: string | null;
};

function buildHeaders(apiKey?: string, includeJson = false): HeadersInit {
  const headers: Record<string, string> = {};
  if (includeJson) {
    headers["Content-Type"] = "application/json";
  }
  if (apiKey && apiKey.trim().length > 0) {
    headers["X-Renderer-Api-Key"] = apiKey.trim();
    headers["X-Manim-Api-Key"] = apiKey.trim();
  }
  return headers;
}

function normalizeBaseUrl(baseUrl: string): string {
  return baseUrl.replace(/\/+$/, "");
}

export async function checkRendererHealth(cfg: RendererConfig): Promise<RendererHealth | null> {
  if (cfg.backend === "cloudflare_containers") {
    if (!cfg.renderQueue) return null;
    return {
      status: "ok",
      service: "cloudflare-containers+queues",
      latexAvailable: false,
      ffmpegAvailable: true,
      ffprobeAvailable: true,
      activeRenders: 0,
      queuedRenders: 0,
      maxConcurrentRenders: 3,
      totalJobs: 0,
    };
  }

  try {
    const res = await fetch(`${normalizeBaseUrl(cfg.baseUrl)}/health`, {
      method: "GET",
      signal: AbortSignal.timeout(4000),
    });
    if (!res.ok) return null;
    return (await res.json()) as RendererHealth;
  } catch {
    return null;
  }
}

export async function submitRendererJob(
  cfg: RendererConfig,
  jobId: string,
  prompt: string,
  opts: {
    resolution?: "480p" | "720p" | "1080p";
    fps?: number;
    style?: string;
    sceneIR?: SceneIR | null;
  } = {},
): Promise<RendererJobState> {
  const res = await fetch(`${normalizeBaseUrl(cfg.baseUrl)}/api/generate`, {
    method: "POST",
    headers: buildHeaders(cfg.apiKey, true),
    body: JSON.stringify({
      jobId,
      prompt,
      resolution: opts.resolution ?? "480p",
      fps: opts.fps ?? 15,
      style: opts.style === "general" ? "general" : "educational",
      sceneIR: opts.sceneIR ?? null,
    }),
    signal: AbortSignal.timeout(10000),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`Renderer rejected job (${res.status}): ${text.slice(0, 240)}`);
  }
  return (await res.json()) as RendererJobState;
}

export async function getRendererJob(
  cfg: RendererConfig,
  jobId: string,
): Promise<RendererJobState | null> {
  const res = await fetch(
    `${normalizeBaseUrl(cfg.baseUrl)}/api/jobs/${encodeURIComponent(jobId)}`,
    {
      method: "GET",
      headers: buildHeaders(cfg.apiKey),
      signal: AbortSignal.timeout(5000),
    },
  );
  if (res.status === 404) return null;
  if (!res.ok) {
    throw new Error(`Renderer status check failed (${res.status}).`);
  }
  return (await res.json()) as RendererJobState;
}

export async function cancelRendererJob(
  cfg: RendererConfig,
  jobId: string,
): Promise<RendererJobState | null> {
  const res = await fetch(
    `${normalizeBaseUrl(cfg.baseUrl)}/api/jobs/${encodeURIComponent(jobId)}/cancel`,
    {
      method: "POST",
      headers: buildHeaders(cfg.apiKey),
      signal: AbortSignal.timeout(5000),
    },
  );
  if (res.status === 404) return null;
  if (!res.ok) {
    throw new Error(`Renderer cancel failed (${res.status}).`);
  }
  return (await res.json()) as RendererJobState;
}

export async function deleteRendererJob(cfg: RendererConfig, jobId: string): Promise<void> {
  try {
    await fetch(`${normalizeBaseUrl(cfg.baseUrl)}/render/jobs/${encodeURIComponent(jobId)}`, {
      method: "DELETE",
      headers: buildHeaders(cfg.apiKey),
      signal: AbortSignal.timeout(5000),
    });
  } catch {
    // Best-effort cleanup
  }
}

export type RendererSceneState = {
  id: string;
  jobId: string;
  sceneIndex: number;
  sceneType: string;
  title: string;
  status: string;
  progress: number;
  durationSec: number | null;
  videoPath: string | null;
  videoUrl: string | null;
};

export async function getRendererScenes(
  cfg: RendererConfig,
  jobId: string,
): Promise<RendererSceneState[]> {
  try {
    const res = await fetch(
      `${normalizeBaseUrl(cfg.baseUrl)}/api/jobs/${encodeURIComponent(jobId)}/scenes`,
      {
        method: "GET",
        headers: buildHeaders(cfg.apiKey),
        signal: AbortSignal.timeout(5000),
      },
    );
    if (!res.ok) return [];
    const data = (await res.json()) as { scenes?: RendererSceneState[] };
    return data.scenes ?? [];
  } catch {
    return [];
  }
}

export function buildRendererVideoUrl(
  cfg: RendererConfig,
  jobId: string,
  sceneId?: string | null,
): string {
  const base = normalizeBaseUrl(cfg.baseUrl);
  if (sceneId && /^[a-zA-Z0-9_-]{1,64}$/.test(sceneId)) {
    return `${base}/api/jobs/${encodeURIComponent(jobId)}/scenes/${encodeURIComponent(sceneId)}/video`;
  }
  return `${base}/api/videos/${encodeURIComponent(jobId)}`;
}
