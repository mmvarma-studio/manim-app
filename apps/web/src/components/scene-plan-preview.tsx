import type { ParseResult } from "@manim-app/scene-engine";
import { AlertTriangle, CheckCircle2, ChevronDown, Clock, Layers, Shapes } from "lucide-react";
import { useState } from "react";

type Props = {
  result: ParseResult;
  onSelectSuggestion?: (prompt: string) => void;
};

export function ScenePlanPreview({ result, onSelectSuggestion }: Props) {
  const [showJson, setShowJson] = useState(false);

  if (!result.ok) {
    return (
      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm">
        <div className="flex items-start gap-2 text-amber-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <div className="space-y-2">
            <p className="font-medium">{result.error}</p>
            {result.unsupportedSegments.length > 0 && (
              <p className="text-xs text-amber-200/80">
                Unsupported segments: {result.unsupportedSegments.join(", ")}
              </p>
            )}
            {result.suggestions.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {result.suggestions.slice(0, 4).map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => onSelectSuggestion?.(suggestion)}
                    className="rounded-md border border-amber-400/30 bg-slate-950/60 px-2 py-1 text-left text-xs text-amber-100 transition hover:bg-amber-500/20"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  const { sceneIR, diagnostics } = result;
  const primaryScene = sceneIR.scenes[0];

  return (
    <div className="rounded-xl border border-white/10 bg-slate-900/70 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span className="text-sm font-medium text-white">{sceneIR.title}</span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="rounded border border-blue-400/30 bg-blue-500/15 px-2 py-0.5 font-medium capitalize text-blue-300">
            {sceneIR.category}
          </span>
          {diagnostics.matchedTemplate && (
            <span className="rounded border border-purple-400/30 bg-purple-500/15 px-2 py-0.5 font-mono text-purple-200">
              {diagnostics.matchedTemplate}
            </span>
          )}
          <span className="inline-flex items-center gap-1 rounded border border-white/10 bg-white/5 px-2 py-0.5 text-slate-300">
            <Clock className="h-3 w-3" />
            ~{diagnostics.estimatedDurationSec}s
          </span>
        </div>
      </div>

      <p className="mt-2 text-xs text-slate-400">{sceneIR.summary}</p>

      {primaryScene && (
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <div className="rounded-lg border border-white/5 bg-slate-950/60 p-2.5">
            <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">
              <Shapes className="h-3 w-3" />
              Objects ({primaryScene.objects.length})
            </div>
            <div className="flex flex-wrap gap-1.5">
              {primaryScene.objects.map((obj) => (
                <span
                  key={obj.id}
                  className="inline-flex items-center gap-1 rounded bg-white/5 px-1.5 py-0.5 font-mono text-[11px] text-slate-200"
                >
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: obj.color }}
                  />
                  {obj.type}
                </span>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-white/5 bg-slate-950/60 p-2.5">
            <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">
              <Layers className="h-3 w-3" />
              Timeline ({primaryScene.actions.length})
            </div>
            <div className="flex flex-wrap gap-1.5">
              {primaryScene.actions.slice(0, 8).map((act) => (
                <span
                  key={act.id}
                  className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[11px] text-slate-300"
                >
                  {act.type}
                  {act.direction ? `→${act.direction}` : ""}
                </span>
              ))}
              {primaryScene.actions.length > 8 && (
                <span className="px-1 py-0.5 text-[11px] text-slate-500">
                  +{primaryScene.actions.length - 8} more
                </span>
              )}
            </div>
          </div>
        </div>
      )}

      {sceneIR.warnings.length > 0 && (
        <div className="mt-3 rounded-lg border border-amber-500/20 bg-amber-500/10 p-2 text-xs text-amber-200">
          {sceneIR.warnings.map((w, idx) => (
            <div key={`${w.code}-${idx}`}>
              • {w.message} {w.segment ? `("${w.segment}")` : ""}
            </div>
          ))}
        </div>
      )}

      <div className="mt-3">
        <button
          type="button"
          onClick={() => setShowJson((prev) => !prev)}
          className="inline-flex items-center gap-1 text-xs text-slate-400 transition hover:text-slate-200"
        >
          <ChevronDown className={`h-3.5 w-3.5 transition ${showJson ? "rotate-180" : ""}`} />
          {showJson ? "Hide" : "Inspect"} validated SceneIR JSON
        </button>
        {showJson && (
          <pre className="mt-2 max-h-60 overflow-auto rounded-lg border border-white/10 bg-slate-950 p-3 font-mono text-[11px] leading-relaxed text-slate-300">
            {JSON.stringify(sceneIR, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}
