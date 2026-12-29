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

function formatRendererError(action: string, status: number, body: string): string {
  const trimmed = body.trim();
  if (status === 530 || trimmed.includes("error code: 1033")) {
    return "Your laptop Manim renderer tunnel is offline or outdated (Cloudflare 530 / 1033). Run start-live-renderer.ps1 on your laptop to reconnect.";
  }
  if (status === 502 || status === 504) {
    return `Laptop Manim renderer is temporarily unreachable (HTTP ${status}). Make sure uvicorn is running on port 8000.`;
  }
  return `Renderer ${action} (${status}): ${trimmed.slice(0, 240)}`;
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
    theme?: "light" | "dark_3b1b";
    includeAudio?: boolean;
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
      theme: opts.theme ?? "light",
      includeAudio: opts.includeAudio ?? false,
      sceneIR: opts.sceneIR ?? null,
    }),
    signal: AbortSignal.timeout(10000),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(formatRendererError("rejected job", res.status, text));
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
    const text = await res.text().catch(() => "");
    throw new Error(formatRendererError("status check failed", res.status, text));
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
    const text = await res.text().catch(() => "");
    throw new Error(formatRendererError("cancel failed", res.status, text));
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

export type RendererInspectionData = {
  title: string;
  prompt: string;
  theme?: string;
  domains?: string[];
  conceptId?: string | null;
  selectedTools?: string[];
  sceneSpec?: Record<string, unknown> | null;
  completenessReport?: {
    scorePct: number;
    passed: boolean;
    coveredObjects: string[];
    missingObjects: string[];
    coveredActions: string[];
    missingActions: string[];
    coveredConcepts: string[];
    missingConcepts: string[];
    coveredRelationships: string[];
    missingRelationships: string[];
    coveredFormulas: string[];
    missingFormulas: string[];
    sequencePreserved: boolean;
    sequenceIssues: string[];
    illustrativeItems: string[];
    unsupportedParts: string[];
    recommendations: string[];
  } | null;
  validationReport?: {
    ok: boolean;
    checks: Array<{ id: string; name: string; passed: boolean; message: string; severity: string }>;
    errors: string[];
    warnings: string[];
    repairAttempts: number;
    repairs: Array<{ attempt: number; sceneId: string; issue: string; action: string; resolved: boolean }>;
  } | null;
  scientificValidation?: {
    ok: boolean;
    fidelity: string;
    checks: Array<{ id: string; passed: boolean; fidelity: string; message: string }>;
    warnings: string[];
    approximations: string[];
  } | null;
  generatedCode?: string;
  sceneFiles?: Array<{ sceneId: string; className: string; filename: string; source: string }>;
  toolchainStatus?: {
    ok: boolean;
    pythonVersion?: string;
    miktexDetected?: boolean;
    latexCompileVerified?: boolean;
    recommendations?: string[];
    checks?: Record<
      string,
      {
        available: boolean;
        optional?: boolean;
        version?: string | null;
        verified?: boolean;
        detail?: string;
        fallback?: string | null;
      }
    >;
  } | null;
};

export async function getRendererJobInspect(
  cfg: RendererConfig,
  jobId: string,
): Promise<RendererInspectionData | null> {
  if (cfg.backend === "cloudflare_containers") return null;
  try {
    const res = await fetch(
      `${normalizeBaseUrl(cfg.baseUrl)}/api/jobs/${encodeURIComponent(jobId)}/inspect`,
      {
        method: "GET",
        headers: buildHeaders(cfg.apiKey),
        signal: AbortSignal.timeout(6000),
      },
    );
    if (!res.ok) return null;
    return (await res.json()) as RendererInspectionData;
  } catch {
    return null;
  }
}

export async function getRendererToolchainStatus(
  cfg: RendererConfig,
): Promise<RendererInspectionData["toolchainStatus"]> {
  if (cfg.backend === "cloudflare_containers") return null;
  try {
    const res = await fetch(`${normalizeBaseUrl(cfg.baseUrl)}/api/toolchain/status`, {
      method: "GET",
      headers: buildHeaders(cfg.apiKey),
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) return null;
    return (await res.json()) as RendererInspectionData["toolchainStatus"];
  } catch {
    return null;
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
