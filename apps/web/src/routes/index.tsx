import { planPromptToSceneIR, SUPPORTED_EXAMPLES } from "@manim-app/scene-engine";
import { Button } from "@manim-app/ui/components/button";
import { Textarea } from "@manim-app/ui/components/textarea";
import { useQuery } from "@tanstack/react-query";
import { Link, createFileRoute, redirect } from "@tanstack/react-router";
import { ArrowRight, CheckCircle2, Cpu, Film, ShieldCheck, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";

import { ScenePlanPreview } from "@/components/scene-plan-preview";
import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/")({
  beforeLoad: () => {
    throw redirect({ to: "/studio" });
  },
  component: HomeComponent,
});

function HomeComponent() {
  const trpc = useTRPC();
  const [prompt, setPrompt] = useState<string>(SUPPORTED_EXAMPLES[4]);
  const apiHealth = useQuery(trpc.healthCheck.queryOptions());
  const rendererHealth = useQuery({
    ...trpc.jobs.health.queryOptions(),
    retry: false,
  });

  const previewResult = useMemo(
    () => planPromptToSceneIR(prompt, { preset: "480p15" }),
    [prompt],
  );

  return (
    <main className="min-h-full bg-gradient-to-b from-slate-950 via-slate-950 to-slate-900 text-slate-100">
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="mx-auto max-w-3xl text-center">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-blue-400/30 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-300">
            <ShieldCheck className="h-3.5 w-3.5" />
            100% Deterministic · Zero LLMs · Real Manim MP4s
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Turn plain text into{" "}
            <span className="bg-gradient-to-r from-blue-400 via-cyan-300 to-emerald-400 bg-clip-text text-transparent">
              Manim animations
            </span>
          </h1>
          <p className="mt-4 text-base text-slate-300 sm:text-lg">
            Write a sentence for a shape, motion, equation, or lesson. Our rule-based parser builds
            a validated SceneIR and renders a real downloadable H.264 MP4 using Manim Community
            Edition and FFmpeg.
          </p>
          <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
            <Link to="/studio">
              <Button size="lg" className="gap-2 bg-blue-600 text-white hover:bg-blue-500">
                <Film className="h-4 w-4" />
                Open Manim Studio
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/login">
              <Button
                size="lg"
                variant="outline"
                className="border-white/15 bg-white/5 text-slate-100 hover:bg-white/10"
              >
                Sign in / Create Account
              </Button>
            </Link>
          </div>
        </div>

        {/* Interactive Public SceneIR Preview Sandbox */}
        <section className="mx-auto mt-12 max-w-4xl rounded-2xl border border-white/10 bg-slate-900/60 p-6 shadow-2xl shadow-black/40 backdrop-blur">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-medium text-white">
              <Sparkles className="h-4 w-4 text-blue-400" />
              Live SceneIR Preview (runs locally in your browser)
            </div>
            <span className="font-mono text-[11px] text-slate-400">
              No login required to preview
            </span>
          </div>

          <Textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            rows={2}
            placeholder="Try: Create a blue circle and move it to the right."
            className="resize-none border-white/10 bg-slate-950/80 text-white placeholder:text-slate-500"
          />

          <div className="mt-3 flex flex-wrap gap-1.5">
            {SUPPORTED_EXAMPLES.map((example) => (
              <button
                key={example}
                type="button"
                onClick={() => setPrompt(example)}
                className={`rounded-full border px-2.5 py-1 text-xs transition ${
                  prompt === example
                    ? "border-blue-400/50 bg-blue-500/20 text-blue-200"
                    : "border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
                }`}
              >
                {example}
              </button>
            ))}
          </div>

          <div className="mt-4">
            <ScenePlanPreview result={previewResult} onSelectSuggestion={setPrompt} />
          </div>
        </section>

        {/* System Status Strip */}
        <section className="mx-auto mt-8 grid max-w-4xl gap-3 sm:grid-cols-3">
          <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-slate-900/50 p-3.5 text-sm">
            <span
              className={`h-2.5 w-2.5 rounded-full ${apiHealth.data ? "bg-emerald-400" : "bg-red-400"}`}
            />
            <div>
              <div className="font-medium text-white">Web API (tRPC)</div>
              <div className="text-xs text-slate-400">
                {apiHealth.isLoading ? "Checking..." : apiHealth.data ? "Connected" : "Offline"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-slate-900/50 p-3.5 text-sm">
            <Cpu className="h-4 w-4 text-blue-400" />
            <div>
              <div className="font-medium text-white">FastAPI Renderer</div>
              <div className="text-xs text-slate-400">
                {rendererHealth.data?.online
                  ? `Online · ${rendererHealth.data.maxConcurrentRenders} workers`
                  : "Offline (run pnpm dev:all)"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-slate-900/50 p-3.5 text-sm">
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            <div>
              <div className="font-medium text-white">LaTeX & FFmpeg</div>
              <div className="text-xs text-slate-400">
                {rendererHealth.data?.online
                  ? `LaTeX: ${rendererHealth.data.latexAvailable ? "Ready" : "Fallback"} · FFmpeg: ${rendererHealth.data.ffmpegAvailable ? "Ready" : "Missing"}`
                  : "Waiting for renderer"}
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
