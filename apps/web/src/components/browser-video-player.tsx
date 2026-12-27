import { drawVisualFlow, drawVisualGrid, drawVisualObj } from "@/lib/visual-renderer/objects";
import type { VisualStory } from "@/lib/visual-renderer/types";
import { Download, Loader2, Pause, Play, RotateCcw } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

type IndexedScene = {
  id: string;
  title: string;
  subtitle: string;
  background?: string;
  start: number;
  duration: number;
  index: number;
};

export function BrowserVideoPlayer({
  story,
  title,
  width = 1280,
  height = 720,
  fps = 30,
}: {
  story: VisualStory;
  title: string;
  width?: number;
  height?: number;
  fps?: number;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const rafRef = useRef<number | null>(null);
  const lastTsRef = useRef<number | null>(null);

  const { indexed, totalDuration } = useMemo(() => {
    const out: IndexedScene[] = [];
    let cursor = 0;
    story.scenes.forEach((sc, index) => {
      const duration = Math.max(2.5, sc.duration || 6.0);
      out.push({
        id: sc.id,
        title: sc.title,
        subtitle: sc.subtitle,
        background: sc.background,
        start: cursor,
        duration,
        index,
      });
      cursor += duration;
    });
    return { indexed: out, totalDuration: Math.max(2.5, cursor) };
  }, [story]);

  const [playing, setPlaying] = useState(true);
  const [currentTime, setCurrentTime] = useState(0);
  const [exporting, setExporting] = useState(false);

  const renderFrame = useCallback(
    (timeSec: number) => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      const meta =
        indexed.find((s) => timeSec >= s.start && timeSec < s.start + s.duration) ??
        indexed[indexed.length - 1];
      const scene = meta ? story.scenes[meta.index] : undefined;
      if (!meta || !scene) return;

      const localTime = Math.max(0, timeSec - meta.start);

      const isLight = story.theme !== "dark";

      if (isLight) {
        ctx.fillStyle = scene.background ?? "#F8FAFC";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      } else {
        const bgGrad = ctx.createRadialGradient(
          canvas.width * 0.5,
          canvas.height * 0.45,
          canvas.width * 0.08,
          canvas.width * 0.5,
          canvas.height * 0.5,
          canvas.width * 0.72,
        );
        bgGrad.addColorStop(0, scene.background ?? "#13203A");
        bgGrad.addColorStop(1, "#090F1E");
        ctx.fillStyle = bgGrad;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }

      const unit = canvas.width / 14.2;
      drawVisualGrid(ctx, canvas.width, canvas.height, unit, isLight);

      const cx = canvas.width / 2;
      const cy = canvas.height * 0.46;

      // Draw flows behind objects first
      for (const flow of scene.flows) {
        drawVisualFlow(ctx, flow, localTime, cx, cy, unit);
      }
      // Draw procedural objects on top
      for (const obj of scene.objects) {
        drawVisualObj(ctx, obj, localTime, cx, cy, unit);
      }

      // Scene badge top-left
      const badgeLabel = `${meta.index + 1}/${indexed.length} · ${scene.title}`;
      ctx.save();
      ctx.font = `700 ${Math.round(Math.max(12, unit * 0.19))}px system-ui, sans-serif`;
      const tw = Math.min(canvas.width - 36, ctx.measureText(badgeLabel).width + 28);
      ctx.fillStyle = isLight ? "#2563EB" : "rgba(9, 15, 30, 0.78)";
      ctx.strokeStyle = isLight ? "#1D4ED8" : "rgba(139, 92, 246, 0.45)";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect(16, 14, tw, 32, 16);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#FFFFFF";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(badgeLabel, 30, 30);
      ctx.restore();

      // Single concise subtitle line at the bottom
      if (scene.subtitle) {
        ctx.save();
        ctx.font = `500 ${Math.round(Math.max(13, unit * 0.21))}px system-ui, sans-serif`;
        const maxSubW = canvas.width * 0.86;
        const subW = Math.min(maxSubW, ctx.measureText(scene.subtitle).width + 36);
        const subX = (canvas.width - subW) / 2;
        ctx.fillStyle = "rgba(2, 6, 23, 0.8)";
        ctx.strokeStyle = "rgba(255, 255, 255, 0.12)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(subX, canvas.height - 56, subW, 38, 12);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = "#F8FAFC";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(scene.subtitle, canvas.width / 2, canvas.height - 37, maxSubW - 24);
        ctx.restore();
      }
    },
    [indexed, story.scenes],
  );

  useEffect(() => {
    setCurrentTime(0);
    setPlaying(true);
    lastTsRef.current = null;
  }, [story]);

  useEffect(() => {
    renderFrame(currentTime);
  }, [currentTime, renderFrame]);

  useEffect(() => {
    if (!playing || exporting) {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      lastTsRef.current = null;
      return;
    }

    const tick = (ts: number) => {
      if (lastTsRef.current === null) lastTsRef.current = ts;
      const dt = Math.min(0.1, (ts - lastTsRef.current) / 1000);
      lastTsRef.current = ts;
      setCurrentTime((prev) => {
        const next = prev + dt;
        if (next >= totalDuration) {
          setPlaying(false);
          return totalDuration;
        }
        return next;
      });
      rafRef.current = requestAnimationFrame(tick);
    };

    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, [playing, exporting, totalDuration]);

  const handleDownload = async () => {
    const canvas = canvasRef.current;
    if (!canvas || exporting) return;
    if (typeof MediaRecorder === "undefined" || !("captureStream" in canvas)) return;

    setExporting(true);
    setPlaying(false);

    const mimeTypes = [
      "video/webm;codecs=vp9",
      "video/webm;codecs=vp8",
      "video/webm",
      "video/mp4",
    ];
    const mimeType = mimeTypes.find((m) => MediaRecorder.isTypeSupported(m)) ?? "";
    const stream = canvas.captureStream(Math.min(30, Math.max(15, fps)));
    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
    const chunks: BlobPart[] = [];
    recorder.ondataavailable = (ev) => {
      if (ev.data.size > 0) chunks.push(ev.data);
    };

    const done = new Promise<Blob>((resolve) => {
      recorder.onstop = () => resolve(new Blob(chunks, { type: mimeType || "video/webm" }));
    });

    recorder.start();
    const totalMs = totalDuration * 1000;
    const startTs = performance.now();
    await new Promise<void>((resolve) => {
      const step = (now: number) => {
        const tSec = Math.min(totalDuration, (now - startTs) / 1000);
        renderFrame(tSec);
        setCurrentTime(tSec);
        if (now - startTs >= totalMs) {
          resolve();
        } else {
          requestAnimationFrame(step);
        }
      };
      requestAnimationFrame(step);
    });

    recorder.stop();
    const blob = await done;
    const ext = mimeType.includes("mp4") ? "mp4" : "webm";
    const slug = title
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 48);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${slug || "manim-visual"}.${ext}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    setExporting(false);
  };

  return (
    <div className="mx-auto w-full">
      <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#090F1E] shadow-2xl shadow-black/60">
        <canvas
          ref={canvasRef}
          width={width}
          height={height}
          className="aspect-video w-full bg-[#090F1E]"
        />
        <div className="flex flex-wrap items-center gap-3 border-t border-white/10 bg-slate-950/90 px-4 py-2.5 text-xs text-zinc-300">
          <button
            type="button"
            disabled={exporting}
            onClick={() => {
              if (currentTime >= totalDuration - 0.05) setCurrentTime(0);
              setPlaying((p) => !p);
            }}
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-violet-600 text-white transition hover:bg-violet-500 disabled:opacity-50"
            aria-label={playing ? "Pause" : "Play"}
          >
            {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          </button>

          <button
            type="button"
            disabled={exporting}
            onClick={() => {
              setCurrentTime(0);
              setPlaying(true);
            }}
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-white/10 bg-white/5 text-zinc-200 transition hover:bg-white/10 disabled:opacity-50"
            aria-label="Replay"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>

          <input
            type="range"
            min={0}
            max={totalDuration}
            step={0.05}
            value={currentTime}
            disabled={exporting}
            onChange={(e) => {
              setPlaying(false);
              setCurrentTime(Number(e.target.value));
            }}
            className="h-1.5 flex-1 accent-violet-500"
          />

          <span className="min-w-[74px] text-right font-mono text-[11px] text-zinc-400">
            {currentTime.toFixed(1)}s / {totalDuration.toFixed(1)}s
          </span>

          <button
            type="button"
            disabled={exporting}
            onClick={handleDownload}
            className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 font-medium text-zinc-950 transition hover:bg-zinc-200 disabled:opacity-60"
          >
            {exporting ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Exporting...
              </>
            ) : (
              <>
                <Download className="h-3.5 w-3.5" />
                Download Video
              </>
            )}
          </button>
        </div>
      </div>

      {/* Interactive Scene-by-Scene Strip */}
      {indexed.length > 1 && (
        <div className="mt-3 rounded-xl border border-white/10 bg-slate-950/60 p-3">
          <div className="mb-2 flex items-center justify-between text-[11px] font-medium text-zinc-400">
            <span>Scenes ({indexed.length})</span>
            <span>Total {totalDuration.toFixed(0)}s · Click any scene to jump</span>
          </div>
          <div className="flex gap-2 overflow-x-auto pb-1">
            {indexed.map((sc) => {
              const isActive =
                currentTime >= sc.start &&
                (currentTime < sc.start + sc.duration || sc.index === indexed.length - 1);
              return (
                <button
                  key={sc.id}
                  type="button"
                  disabled={exporting}
                  onClick={() => {
                    setCurrentTime(sc.start + 0.01);
                    setPlaying(true);
                  }}
                  className={`shrink-0 rounded-lg border px-3 py-2 text-left text-xs transition ${
                    isActive
                      ? "border-violet-500/70 bg-violet-500/20 text-violet-100"
                      : "border-white/10 bg-white/[0.03] text-zinc-300 hover:bg-white/[0.08]"
                  }`}
                >
                  <div className="flex items-center gap-1.5 font-medium">
                    <span className="font-mono text-[10px] text-violet-300">S{sc.index + 1}</span>
                    <span className="max-w-[160px] truncate">{sc.title}</span>
                  </div>
                  <div className="mt-0.5 font-mono text-[10px] text-zinc-500">
                    {sc.start.toFixed(0)}s · {sc.duration.toFixed(0)}s
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
