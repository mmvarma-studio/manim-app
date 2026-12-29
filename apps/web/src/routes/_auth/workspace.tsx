import type { SceneDslV2, StickmanRig } from "@manim-app/scene-engine";
import { useMutation, useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import {
  CheckCircle2,
  Code2,
  Copy,
  Download,
  Film,
  Layers,
  Loader2,
  Plus,
  Redo2,
  Sparkles,
  Trash2,
  Undo2,
  UserRound,
  Volume2,
  AlertTriangle,
} from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { useI18n } from "@/i18n/use-i18n";
import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/workspace")({
  component: UniversalWorkspacePage,
});

const DEFAULT_RIG: StickmanRig = {
  headRadius: 0.28,
  torsoLength: 0.65,
  armLength: 0.5,
  legLength: 0.62,
  strokeWidth: 4,
  skinColor: "#FDE68A",
  shirtColor: "#2563EB",
  pantsColor: "#1E293B",
  expression: "happy",
  pose: {
    leftShoulderDeg: -35,
    rightShoulderDeg: 35,
    leftElbowDeg: -15,
    rightElbowDeg: 15,
    leftHipDeg: -18,
    rightHipDeg: 18,
    leftKneeDeg: 5,
    rightKneeDeg: -5,
    torsoTiltDeg: 0,
  },
};

type StudioTab = "storyboard" | "editor" | "characters" | "timeline" | "audio" | "code";

function UniversalWorkspacePage() {
  const trpc = useTRPC();
  const { t, lang } = useI18n();
  const [prompt, setPrompt] = useState(
    "Explain 2 + 2 using two groups of apples. Show two apples, introduce two more, combine them, count all four and explain the answer.",
  );
  const [mode, setMode] = useState<"beginner" | "advanced">("beginner");
  const [tab, setTab] = useState<StudioTab>("storyboard");
  const [styleOverride, setStyleOverride] = useState("");
  const [envOverride, setEnvOverride] = useState("");
  const [engineOverride, setEngineOverride] = useState<"auto" | "manim" | "svg" | "html_css_js">("auto");
  const [dsl, setDsl] = useState<SceneDslV2 | null>(null);
  const [history, setHistory] = useState<SceneDslV2[]>([]);
  const [future, setFuture] = useState<SceneDslV2[]>([]);
  const [selectedSceneIdx, setSelectedSceneIdx] = useState(0);
  const [manimCode, setManimCode] = useState("");
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [rig, setRig] = useState<StickmanRig>(DEFAULT_RIG);
  const [charName, setCharName] = useState("Student Stickman");
  const [exportFormat, setExportFormat] = useState<"mp4" | "webm" | "gif">("mp4");
  const [exportRes, setExportRes] = useState("1920x1080@30");
  const [synthesizeTts, setSynthesizeTts] = useState(false);

  const kbQ = useQuery(trpc.planner.knowledge.queryOptions());
  const voicesQ = useQuery({ ...trpc.audio.ttsVoices.queryOptions(), retry: false });
  const jobQ = useQuery({
    ...trpc.planner.queueJobStatus.queryOptions({ id: activeJobId ?? "none" }),
    enabled: Boolean(activeJobId),
    refetchInterval: 2000,
  });

  const planMut = useMutation(
    trpc.planner.planV2.mutationOptions({
      onSuccess: (res) => {
        const next = res.dsl as SceneDslV2;
        setHistory([]);
        setFuture([]);
        setDsl(next);
        setSelectedSceneIdx(0);
        setManimCode(res.manimCode);
        toast.success(`Planned ${next.scenes.length} deterministic scenes`);
      },
      onError: (e) => toast.error(e.message),
    }),
  );

  const renderMut = useMutation(
    trpc.planner.enqueueRenderV2.mutationOptions({
      onSuccess: (res) => {
        setActiveJobId(res.id);
        toast.success("Render job submitted");
      },
      onError: (e) => toast.error(e.message),
    }),
  );

  const saveCharMut = useMutation(
    trpc.characters.save.mutationOptions({
      onSuccess: () => toast.success("Character preset saved to library"),
    }),
  );

  const pushDsl = (next: SceneDslV2) => {
    if (dsl) {
      setHistory((h) => [...h.slice(-19), dsl]);
      setFuture([]);
    }
    setDsl(next);
  };

  const undo = () => {
    if (!history.length || !dsl) return;
    const prev = history[history.length - 1]!;
    setHistory((h) => h.slice(0, -1));
    setFuture((f) => [dsl, ...f]);
    setDsl(prev);
  };

  const redo = () => {
    if (!future.length || !dsl) return;
    const next = future[0]!;
    setFuture((f) => f.slice(1));
    setHistory((h) => [...h, dsl]);
    setDsl(next);
  };

  const handlePlan = () => {
    planMut.mutate({
      prompt,
      language: lang,
      styleOverride: styleOverride || undefined,
      environmentOverride: envOverride || undefined,
      engineOverride,
    });
  };

  const handleRender = () => {
    if (!dsl) return;
    const [wh, fpsStr] = exportRes.split("@");
    const [w, h] = (wh ?? "1920x1080").split("x").map(Number);
    const updated: SceneDslV2 = {
      ...dsl,
      exportProfile: {
        ...dsl.exportProfile,
        format: exportFormat,
        codec: exportFormat === "webm" ? "vp9" : exportFormat === "gif" ? "gif" : "h264",
        width: w || 1920,
        height: h || 1080,
        fps: Number(fpsStr) || 30,
      },
    };
    setDsl(updated);
    renderMut.mutate({ dsl: updated, outputName: `${dsl.title.slice(0, 28)}.${exportFormat}`, synthesizeTts });
  };

  const activeScene = dsl?.scenes[selectedSceneIdx];

  return (
    <main className="mx-auto max-w-[1600px] px-4 py-5 text-slate-100">
      {/* Prompt & Mode Bar */}
      <div className="rounded-2xl border border-white/10 bg-slate-900/70 p-4">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Sparkles className="h-4 w-4 text-cyan-400" />
            <span>{t.appName} — Scene DSL v2.0</span>
            <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] text-emerald-300">
              {t.badgeNoAi}
            </span>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <button
              type="button"
              onClick={undo}
              disabled={!history.length}
              className="rounded border border-white/10 p-1.5 hover:bg-white/10 disabled:opacity-40"
              title={t.common.undo}
            >
              <Undo2 className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={redo}
              disabled={!future.length}
              className="rounded border border-white/10 p-1.5 hover:bg-white/10 disabled:opacity-40"
              title={t.common.redo}
            >
              <Redo2 className="h-3.5 w-3.5" />
            </button>
            <div className="flex overflow-hidden rounded-md border border-white/10">
              <button
                type="button"
                onClick={() => setMode("beginner")}
                className={`px-2.5 py-1 ${mode === "beginner" ? "bg-blue-600 text-white" : "bg-slate-950 text-slate-400"}`}
              >
                {t.common.beginner}
              </button>
              <button
                type="button"
                onClick={() => setMode("advanced")}
                className={`px-2.5 py-1 ${mode === "advanced" ? "bg-blue-600 text-white" : "bg-slate-950 text-slate-400"}`}
              >
                {t.common.advanced}
              </button>
            </div>
          </div>
        </div>

        <textarea
          rows={2}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder={t.studio.promptPlaceholder}
          className="w-full resize-none rounded-lg border border-white/10 bg-slate-950 px-3 py-2 text-sm text-white"
        />

        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
          <select
            value={styleOverride}
            onChange={(e) => setStyleOverride(e.target.value)}
            className="rounded-md border border-white/10 bg-slate-950 px-2.5 py-1.5"
          >
            <option value="">Style: Auto</option>
            <option value="math_viz">Math Visualization</option>
            <option value="physics_viz">Physics Visualization</option>
            <option value="chemistry_viz">Chemistry Visualization</option>
            <option value="biology_viz">Biology Visualization</option>
            <option value="educational_cartoon">Educational Cartoon</option>
            <option value="stickman">Stickman Animation</option>
            <option value="storytelling">Storytelling</option>
            <option value="scientific_illustration">Scientific Illustration</option>
            <option value="minimalist_diagram">Minimalist Diagram</option>
            <option value="professional_presentation">Professional Presentation</option>
          </select>
          <select
            value={envOverride}
            onChange={(e) => setEnvOverride(e.target.value)}
            className="rounded-md border border-white/10 bg-slate-950 px-2.5 py-1.5"
          >
            <option value="">Environment: Auto</option>
            {(kbQ.data?.environments ?? []).map((e) => (
              <option key={e.id} value={e.id}>{e.labelEn}</option>
            ))}
          </select>
          <select
            value={engineOverride}
            onChange={(e) => setEngineOverride(e.target.value as typeof engineOverride)}
            className="rounded-md border border-white/10 bg-slate-950 px-2.5 py-1.5"
          >
            <option value="auto">Engine: Auto</option>
            <option value="manim">Manim CE</option>
            <option value="svg">SVG Rig</option>
            <option value="html_css_js">HTML/CSS/JS (fallback safe)</option>
          </select>
          <button
            type="button"
            onClick={handlePlan}
            disabled={planMut.isPending}
            className="flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-1.5 font-medium text-white hover:bg-blue-500 disabled:opacity-50"
          >
            {planMut.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            {t.studio.planScene}
          </button>

          <div className="ml-auto flex flex-wrap items-center gap-2">
            <select
              value={exportRes}
              onChange={(e) => setExportRes(e.target.value)}
              className="rounded-md border border-white/10 bg-slate-950 px-2 py-1.5"
            >
              <option value="1920x1080@30">1920×1080 · 30 FPS (Default)</option>
              <option value="1080x1920@30">Portrait 1080×1920 · 30 FPS</option>
              <option value="1080x1080@30">Square 1080×1080 · 30 FPS</option>
              <option value="854x480@15">Draft 480p · 15 FPS</option>
            </select>
            <select
              value={exportFormat}
              onChange={(e) => setExportFormat(e.target.value as typeof exportFormat)}
              className="rounded-md border border-white/10 bg-slate-950 px-2 py-1.5"
            >
              <option value="mp4">MP4/H.264</option>
              <option value="webm">WebM/VP9</option>
              <option value="gif">GIF</option>
            </select>
            <label className="flex items-center gap-1 text-[11px] text-slate-300">
              <input
                type="checkbox"
                checked={synthesizeTts}
                onChange={(e) => setSynthesizeTts(e.target.checked)}
              />
              Offline TTS
            </label>
            <button
              type="button"
              onClick={handleRender}
              disabled={!dsl || renderMut.isPending}
              className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-1.5 font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              <Film className="h-3.5 w-3.5" /> {t.common.render}
            </button>
          </div>
        </div>
      </div>

      {/* Render status */}
      {jobQ.data && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-2.5 text-xs">
          <div className="flex items-center gap-2">
            {jobQ.data.status === "completed" ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            ) : (
              <Loader2 className="h-4 w-4 animate-spin text-cyan-300" />
            )}
            <span className="font-semibold capitalize">{jobQ.data.status}</span>
            <span>· {jobQ.data.progress}%</span>
          </div>
          {jobQ.data.status === "completed" && (
            <a
              href={`/api/v2/jobs/${jobQ.data.id}/video`}
              className="flex items-center gap-1 rounded bg-emerald-600 px-3 py-1 font-medium text-white"
            >
              <Download className="h-3.5 w-3.5" /> Download Output
            </a>
          )}
        </div>
      )}

      {/* Workspace Tabs */}
      <div className="mt-4 flex flex-wrap gap-1.5">
        {(
          [
            { id: "storyboard", label: t.studio.storyboard, icon: Layers },
            { id: "editor", label: t.studio.sceneEditor, icon: Sparkles },
            { id: "characters", label: t.studio.characterEditor, icon: UserRound },
            { id: "timeline", label: t.studio.timeline, icon: Film },
            { id: "audio", label: t.studio.audioStudio, icon: Volume2 },
            ...(mode === "advanced" ? [{ id: "code", label: t.studio.codeInspector, icon: Code2 }] : []),
          ] as const
        ).map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id as StudioTab)}
            className={`flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${
              tab === id
                ? "border-blue-400/50 bg-blue-500/20 text-blue-200"
                : "border-white/10 bg-slate-900/60 text-slate-300 hover:bg-white/5"
            }`}
          >
            <Icon className="h-3.5 w-3.5" /> {label}
          </button>
        ))}
      </div>

      {/* Main Panel */}
      <section className="mt-4 rounded-2xl border border-white/10 bg-slate-900/60 p-5">
        {!dsl && tab !== "characters" && (
          <p className="py-12 text-center text-sm text-slate-400">
            Click <strong className="text-white">{t.studio.planScene}</strong> to generate a deterministic Scene DSL v2.0 plan from your prompt.
          </p>
        )}

        {dsl && tab === "storyboard" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-emerald-300">
                Validation: {dsl.validation.ok ? "PASS" : "CHECK"} ({dsl.validation.fidelity})
              </span>
              <span className="rounded bg-white/10 px-2 py-0.5">Subject: {dsl.subject}</span>
              <span className="rounded bg-white/10 px-2 py-0.5">Language: {dsl.language.toUpperCase()}</span>
              <span className="rounded bg-white/10 px-2 py-0.5">Style: {dsl.style}</span>
              <span className="rounded bg-white/10 px-2 py-0.5">Env: {dsl.defaultEnvironment}</span>
            </div>
            {(dsl.validation.warnings ?? []).map((w) => (
              <div key={w} className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs text-amber-200">
                <AlertTriangle className="h-4 w-4 shrink-0" /> {w}
              </div>
            ))}
            <div className="grid gap-3 md:grid-cols-3">
              {dsl.scenes.map((sc, idx) => (
                <article
                  key={sc.id}
                  onClick={() => setSelectedSceneIdx(idx)}
                  className={`cursor-pointer rounded-xl border p-4 transition ${
                    selectedSceneIdx === idx
                      ? "border-blue-400 bg-blue-500/10"
                      : "border-white/10 bg-slate-950/60 hover:border-white/25"
                  }`}
                >
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span>Scene {idx + 1} · {sc.role}</span>
                    <span className="rounded bg-white/10 px-1.5 py-0.5 font-mono">{sc.engine}</span>
                  </div>
                  <h3 className="mt-1 font-semibold text-white">{sc.title}</h3>
                  <p className="mt-1 text-xs text-slate-400">{sc.narration}</p>
                  <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                    <span>{sc.objects.length} objects · {sc.durationSec}s</span>
                    <div className="flex gap-1">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          const copy = { ...sc, id: `${sc.id}_copy_${Date.now().toString().slice(-3)}` };
                          const scenes = [...dsl.scenes];
                          scenes.splice(idx + 1, 0, copy);
                          pushDsl({ ...dsl, scenes });
                        }}
                        className="rounded p-1 hover:bg-white/10"
                      >
                        <Copy className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={dsl.scenes.length <= 1}
                        onClick={(e) => {
                          e.stopPropagation();
                          pushDsl({ ...dsl, scenes: dsl.scenes.filter((_, i) => i !== idx) });
                        }}
                        className="rounded p-1 text-red-400 hover:bg-red-500/10 disabled:opacity-30"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </article>
              ))}
              <button
                type="button"
                onClick={() => {
                  const newSc = {
                    ...dsl.scenes[dsl.scenes.length - 1]!,
                    id: `scene_${dsl.scenes.length + 1}`,
                    title: `Scene ${dsl.scenes.length + 1}`,
                    narration: "",
                  };
                  pushDsl({ ...dsl, scenes: [...dsl.scenes, newSc] });
                }}
                className="flex min-h-[120px] flex-col items-center justify-center rounded-xl border border-dashed border-white/15 text-xs text-slate-400 hover:border-blue-400 hover:text-white"
              >
                <Plus className="mb-1 h-5 w-5" /> Add Scene
              </button>
            </div>
          </div>
        )}

        {dsl && tab === "editor" && activeScene && (
          <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
            <div className="relative h-[420px] overflow-hidden rounded-xl border border-white/10 bg-slate-50">
              <div className="absolute left-0 right-0 top-3 text-center text-sm font-bold text-slate-900">
                {activeScene.title}
              </div>
              {activeScene.objects.map((o) => {
                const leftPct = 50 + (o.transform.position[0] / 7.1) * 42;
                const topPct = 52 - (o.transform.position[1] / 4.0) * 38;
                return (
                  <div
                    key={o.id}
                    className="absolute flex -translate-x-1/2 -translate-y-1/2 flex-col items-center"
                    style={{ left: `${leftPct}%`, top: `${topPct}%`, opacity: o.transform.opacity }}
                  >
                    <div
                      className="flex h-12 w-12 items-center justify-center rounded-full border-2 border-slate-900/20 text-[10px] font-bold text-white shadow"
                      style={{ background: o.color, transform: `scale(${Math.min(1.8, Math.max(0.5, o.transform.scale))}) rotate(${o.transform.rotationDeg}deg)` }}
                    >
                      {o.assetId.slice(0, 4)}
                    </div>
                    <span className="mt-1 rounded bg-white/90 px-1.5 py-0.5 text-[10px] font-medium text-slate-900 shadow">
                      {o.label || o.assetId}
                    </span>
                  </div>
                );
              })}
              <div className="absolute bottom-3 left-6 right-6 rounded-lg bg-slate-900/80 px-3 py-1.5 text-center text-xs text-white">
                {activeScene.narration}
              </div>
            </div>

            <div className="space-y-3 text-xs">
              <h3 className="font-semibold text-white">Scene Properties</h3>
              <input
                value={activeScene.title}
                onChange={(e) => {
                  const scenes = [...dsl.scenes];
                  scenes[selectedSceneIdx] = { ...activeScene, title: e.target.value };
                  pushDsl({ ...dsl, scenes });
                }}
                className="w-full rounded border border-white/10 bg-slate-950 px-2.5 py-1.5"
              />
              <label className="block space-y-1">
                <span className="text-slate-400">Duration (sec)</span>
                <input
                  type="number"
                  min={0.5}
                  max={60}
                  step={0.5}
                  value={activeScene.durationSec}
                  onChange={(e) => {
                    const scenes = [...dsl.scenes];
                    scenes[selectedSceneIdx] = { ...activeScene, durationSec: Number(e.target.value) || 3 };
                    pushDsl({ ...dsl, scenes });
                  }}
                  className="w-full rounded border border-white/10 bg-slate-950 px-2.5 py-1.5"
                />
              </label>
              <label className="block space-y-1">
                <span className="text-slate-400">Background Environment</span>
                <select
                  value={activeScene.environment}
                  onChange={(e) => {
                    const scenes = [...dsl.scenes];
                    scenes[selectedSceneIdx] = { ...activeScene, environment: e.target.value as typeof activeScene.environment };
                    pushDsl({ ...dsl, scenes });
                  }}
                  className="w-full rounded border border-white/10 bg-slate-950 px-2.5 py-1.5"
                >
                  {(kbQ.data?.environments ?? []).map((en) => (
                    <option key={en.id} value={en.id}>{en.labelEn}</option>
                  ))}
                </select>
              </label>
              <label className="block space-y-1">
                <span className="text-slate-400">Narration & Subtitle</span>
                <textarea
                  rows={3}
                  value={activeScene.narration}
                  onChange={(e) => {
                    const scenes = [...dsl.scenes];
                    scenes[selectedSceneIdx] = { ...activeScene, narration: e.target.value };
                    pushDsl({ ...dsl, scenes });
                  }}
                  className="w-full rounded border border-white/10 bg-slate-950 p-2"
                />
              </label>
            </div>
          </div>
        )}

        {tab === "characters" && (
          <div className="grid gap-6 md:grid-cols-[260px_1fr]">
            <div className="flex items-center justify-center rounded-xl border border-white/10 bg-slate-50 p-6">
              <svg viewBox="-100 -120 200 260" className="h-64 w-48">
                <line x1="0" y1="-20" x2="0" y2="55" stroke={rig.shirtColor} strokeWidth={rig.strokeWidth + 2} strokeLinecap="round" />
                <line x1="0" y1="-5" x2={-42 * rig.armLength * 2} y2={28 + rig.pose.leftShoulderDeg * 0.4} stroke={rig.shirtColor} strokeWidth={rig.strokeWidth} strokeLinecap="round" />
                <line x1="0" y1="-5" x2={42 * rig.armLength * 2} y2={28 - rig.pose.rightShoulderDeg * 0.4} stroke={rig.shirtColor} strokeWidth={rig.strokeWidth} strokeLinecap="round" />
                <line x1="0" y1="55" x2={-28} y2={115} stroke={rig.pantsColor} strokeWidth={rig.strokeWidth + 1} strokeLinecap="round" />
                <line x1="0" y1="55" x2={28} y2={115} stroke={rig.pantsColor} strokeWidth={rig.strokeWidth + 1} strokeLinecap="round" />
                <circle cx="0" cy="-48" r={rig.headRadius * 100} fill={rig.skinColor} stroke="#0F172A" strokeWidth={rig.strokeWidth} />
                <circle cx="-9" cy="-52" r="3" fill="#0F172A" />
                <circle cx="9" cy="-52" r="3" fill="#0F172A" />
                <path
                  d={rig.expression === "sad" ? "M -10 -34 Q 0 -44 10 -34" : rig.expression === "surprised" ? "M -6 -36 A 6 6 0 1 0 6 -36 A 6 6 0 1 0 -6 -36" : "M -10 -40 Q 0 -30 10 -40"}
                  stroke="#0F172A"
                  strokeWidth="2.5"
                  fill="none"
                />
              </svg>
            </div>
            <div className="space-y-3 text-xs">
              <h3 className="text-base font-semibold text-white">2D Stickman & Character Editor</h3>
              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  value={charName}
                  onChange={(e) => setCharName(e.target.value)}
                  className="rounded border border-white/10 bg-slate-950 px-3 py-2"
                  placeholder="Character name"
                />
                <select
                  value={rig.expression}
                  onChange={(e) => setRig({ ...rig, expression: e.target.value as StickmanRig["expression"] })}
                  className="rounded border border-white/10 bg-slate-950 px-3 py-2"
                >
                  {["neutral", "happy", "curious", "surprised", "thinking", "sad", "speaking"].map((ex) => (
                    <option key={ex} value={ex}>Expression: {ex}</option>
                  ))}
                </select>
                <label className="flex items-center justify-between rounded border border-white/10 bg-slate-950 px-3 py-2">
                  <span>Shirt Color</span>
                  <input type="color" value={rig.shirtColor} onChange={(e) => setRig({ ...rig, shirtColor: e.target.value })} />
                </label>
                <label className="flex items-center justify-between rounded border border-white/10 bg-slate-950 px-3 py-2">
                  <span>Pants Color</span>
                  <input type="color" value={rig.pantsColor} onChange={(e) => setRig({ ...rig, pantsColor: e.target.value })} />
                </label>
              </div>
              <button
                type="button"
                onClick={() => saveCharMut.mutate({ name: charName, rig })}
                className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-500"
              >
                Save Reusable Character
              </button>
            </div>
          </div>
        )}

        {dsl && tab === "timeline" && (
          <div className="space-y-2 text-xs">
            <h3 className="font-semibold text-white">Multi-Track Timeline ({dsl.scenes.length} scenes)</h3>
            {["Scene Track", "Objects Track", "Text/Subtitles Track", "Audio/SFX Track", "Camera Track"].map((track) => (
              <div key={track} className="grid grid-cols-[150px_1fr] items-center gap-2">
                <span className="text-slate-400">{track}</span>
                <div className="flex gap-1 overflow-x-auto rounded-lg bg-slate-950 p-1.5">
                  {dsl.scenes.map((sc, i) => (
                    <button
                      key={`${track}_${sc.id}`}
                      type="button"
                      onClick={() => setSelectedSceneIdx(i)}
                      style={{ minWidth: `${Math.max(70, Math.round(sc.durationSec * 28))}px` }}
                      className={`truncate rounded px-2 py-1.5 text-left ${
                        selectedSceneIdx === i ? "bg-blue-600 text-white" : "bg-white/10 text-slate-300"
                      }`}
                    >
                      {track === "Scene Track" ? sc.title : track === "Audio/SFX Track" ? `${sc.audioCues.length} cues` : `${sc.durationSec}s`}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {dsl && tab === "audio" && (
          <div className="space-y-3 text-xs">
            <h3 className="font-semibold text-white">Narration & Offline Non-AI TTS Studio</h3>
            <p className="text-slate-400">
              Available OS non-AI voices: {(voicesQ.data ?? []).map((v) => `${v.name} (${v.language})`).join(", ") || "None detected — subtitle track stays synchronized"}
            </p>
            {dsl.scenes.map((sc, i) => (
              <div key={sc.id} className="rounded-lg border border-white/10 bg-slate-950/70 p-3">
                <div className="mb-1 font-medium text-cyan-300">Scene {i + 1}: {sc.title}</div>
                <input
                  value={sc.narration}
                  onChange={(e) => {
                    const scenes = [...dsl.scenes];
                    scenes[i] = { ...sc, narration: e.target.value };
                    pushDsl({ ...dsl, scenes });
                  }}
                  className="w-full rounded border border-white/10 bg-slate-900 px-2.5 py-1.5"
                />
              </div>
            ))}
          </div>
        )}

        {dsl && tab === "code" && (
          <div className="grid gap-4 lg:grid-cols-2">
            <div>
              <h3 className="mb-2 text-xs font-semibold uppercase text-slate-400">Generated Manim Python (Inspectable)</h3>
              <pre className="max-h-[420px] overflow-auto rounded-lg bg-slate-950 p-3 font-mono text-[11px] text-emerald-300">
                {manimCode}
              </pre>
            </div>
            <div>
              <h3 className="mb-2 text-xs font-semibold uppercase text-slate-400">Canonical Scene DSL v2.0 JSON</h3>
              <pre className="max-h-[420px] overflow-auto rounded-lg bg-slate-950 p-3 font-mono text-[11px] text-cyan-300">
                {JSON.stringify(dsl, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </section>
    </main>
  );
}
