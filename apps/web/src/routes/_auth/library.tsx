import { useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { Box, Music, Palette, Search, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/library")({
  component: LibraryPage,
});

function LibraryPage() {
  const trpc = useTRPC();
  const [tab, setTab] = useState<"objects" | "environments" | "concepts" | "audio">("objects");
  const [q, setQ] = useState("");
  const kbQ = useQuery(trpc.planner.knowledge.queryOptions());
  const audioQ = useQuery({ ...trpc.audio.bundledCatalog.queryOptions(), retry: false });

  const filteredObjects = useMemo(() => {
    const items = kbQ.data?.objects ?? [];
    if (!q.trim()) return items;
    const low = q.toLowerCase();
    return items.filter(
      (o) =>
        o.id.includes(low) ||
        o.labelEn.toLowerCase().includes(low) ||
        o.labelTe.includes(q) ||
        o.category.includes(low),
    );
  }, [kbQ.data?.objects, q]);

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 text-slate-100">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Offline Asset & Media Library</h1>
          <p className="text-sm text-slate-400">
            Version {kbQ.data?.manifest.contentVersion ?? "1.0.0"} — strictly zero-AI visual objects, environments, concepts & bundled WAV audio.
          </p>
        </div>
        <div className="relative w-72">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Filter assets (EN / తెలుగు)..."
            className="w-full rounded-lg border border-white/10 bg-slate-900 py-2 pl-9 pr-3 text-sm"
          />
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-2">
        {(
          [
            { id: "objects", label: `Objects (${kbQ.data?.objects.length ?? 0})`, icon: Box },
            { id: "environments", label: `Environments (${kbQ.data?.environments.length ?? 0})`, icon: Palette },
            { id: "concepts", label: `Concepts (${kbQ.data?.concepts.length ?? 0})`, icon: Sparkles },
            { id: "audio", label: `Bundled Audio (${audioQ.data?.length ?? 0})`, icon: Music },
          ] as const
        ).map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`flex items-center gap-2 rounded-lg border px-3.5 py-2 text-xs font-medium ${
              tab === id
                ? "border-blue-400/50 bg-blue-500/20 text-blue-200"
                : "border-white/10 bg-slate-900/60 text-slate-300 hover:bg-white/5"
            }`}
          >
            <Icon className="h-3.5 w-3.5" /> {label}
          </button>
        ))}
      </div>

      {tab === "objects" && (
        <div className="mt-5 grid gap-3 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
          {filteredObjects.map((o) => (
            <div key={o.id} className="rounded-xl border border-white/10 bg-slate-900/60 p-3.5">
              <div className="flex items-center justify-between">
                <span className="font-medium text-white">{o.labelEn}</span>
                <span
                  className="h-3.5 w-3.5 rounded-full border border-white/20"
                  style={{ background: o.defaultColor }}
                />
              </div>
              <div className="mt-0.5 text-xs text-cyan-300">{o.labelTe}</div>
              <div className="mt-2 flex flex-wrap gap-1 text-[10px] text-slate-400">
                <span className="rounded bg-white/5 px-1.5 py-0.5">{o.category}</span>
                <span className="rounded bg-white/5 px-1.5 py-0.5 font-mono">
                  {o.svgFile ? "SVG" : o.manimBuilder ? "Manim" : o.fallbackShape}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "environments" && (
        <div className="mt-5 grid gap-4 md:grid-cols-3">
          {(kbQ.data?.environments ?? []).map((e) => (
            <div key={e.id} className="overflow-hidden rounded-xl border border-white/10 bg-slate-900/60">
              <div
                className="relative h-24 w-full"
                style={{ background: `linear-gradient(180deg, ${e.skyTop}, ${e.skyBottom})` }}
              >
                <div
                  className="absolute bottom-0 left-0 right-0 h-6"
                  style={{ background: e.groundColor }}
                />
              </div>
              <div className="p-3.5">
                <div className="font-semibold text-white">{e.labelEn}</div>
                <div className="text-xs text-cyan-300">{e.labelTe}</div>
                <div className="mt-2 text-[11px] text-slate-400">
                  Layers: {e.layers.map((l) => l.kind).join(", ")}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "concepts" && (
        <div className="mt-5 grid gap-3 md:grid-cols-2">
          {(kbQ.data?.concepts ?? []).map((c) => (
            <div key={c.id} className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-semibold text-white">{c.labelEn}</h3>
                <span className="rounded bg-emerald-500/10 px-2 py-0.5 text-[10px] uppercase text-emerald-300">
                  {c.scientificFidelity}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-400">{c.summaryEn}</p>
              {c.formula && (
                <div className="mt-2 rounded bg-slate-950 px-2.5 py-1 font-mono text-xs text-blue-300">
                  {c.formula}
                </div>
              )}
              <div className="mt-2 text-[11px] text-slate-400">
                Objects: {c.defaultObjects.join(", ")} · Scenes: {c.sceneSequence.length}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "audio" && (
        <div className="mt-5 grid gap-3 md:grid-cols-2">
          {(audioQ.data ?? []).map((a) => (
            <div key={String(a.id)} className="flex items-center justify-between rounded-xl border border-white/10 bg-slate-900/60 p-4">
              <div>
                <div className="font-medium text-white">{String(a.id)}</div>
                <div className="text-xs text-slate-400">{String(a.description)}</div>
              </div>
              <span className="rounded bg-white/10 px-2 py-0.5 text-[10px] uppercase">
                {String(a.kind)}
              </span>
            </div>
          ))}
          {(audioQ.data ?? []).length === 0 && (
            <p className="text-sm text-slate-400">
              Start the local renderer service (`pnpm dev:renderer`) to preview live bundled WAV audio files.
            </p>
          )}
        </div>
      )}
    </main>
  );
}
