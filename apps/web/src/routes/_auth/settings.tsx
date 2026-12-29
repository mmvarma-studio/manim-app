import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { Check, Lock, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { useI18n } from "@/i18n/use-i18n";
import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/settings")({
  component: SettingsPage,
});

function SettingsPage() {
  const trpc = useTRPC();
  const qc = useQueryClient();
  const { lang, setLang } = useI18n();
  const prefQ = useQuery(trpc.settings.getPreferences.queryOptions());
  const [layoutName, setLayoutName] = useState("Default Studio");

  const updatePref = useMutation(
    trpc.settings.updatePreferences.mutationOptions({
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: trpc.settings.getPreferences.queryKey() });
        toast.success("Preferences saved");
      },
    }),
  );

  const saveLayout = useMutation(
    trpc.settings.saveLayout.mutationOptions({
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: trpc.settings.getPreferences.queryKey() });
        toast.success("Workspace layout saved");
      },
    }),
  );

  const pref = prefQ.data?.preferences;

  return (
    <main className="mx-auto max-w-4xl px-4 py-8 text-slate-100">
      <h1 className="text-2xl font-bold">Settings, Workspace & Security</h1>
      <p className="mt-1 text-sm text-slate-400">
        Zero telemetry, offline-first settings, language selection, low-memory optimization, and saved workspace layouts.
      </p>

      <div className="mt-6 space-y-5">
        <section className="rounded-xl border border-white/10 bg-slate-900/60 p-5 space-y-4">
          <h2 className="font-semibold">Language & Workspace Mode</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="space-y-1 text-xs">
              <span className="text-slate-400">Interface Language</span>
              <select
                value={lang}
                onChange={(e) => {
                  const next = e.target.value as "en" | "te";
                  setLang(next);
                  updatePref.mutate({ uiLanguage: next });
                }}
                className="w-full rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
              >
                <option value="en">English (EN)</option>
                <option value="te">తెలుగు (Telugu)</option>
              </select>
            </label>
            <label className="space-y-1 text-xs">
              <span className="text-slate-400">Workspace Complexity</span>
              <select
                value={pref?.workspaceMode ?? "beginner"}
                onChange={(e) =>
                  updatePref.mutate({ workspaceMode: e.target.value as "beginner" | "advanced" })
                }
                className="w-full rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
              >
                <option value="beginner">Beginner (Clean Prompt → Video)</option>
                <option value="advanced">Advanced (Timeline, Physics, DSL & Python)</option>
              </select>
            </label>
            <label className="space-y-1 text-xs">
              <span className="text-slate-400">Theme</span>
              <select
                value={pref?.theme ?? "dark"}
                onChange={(e) => updatePref.mutate({ theme: e.target.value as "light" | "dark" | "studio" })}
                className="w-full rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
              >
                <option value="dark">Dark Studio</option>
                <option value="light">Light Clean</option>
                <option value="studio">Pro Slate</option>
              </select>
            </label>
            <label className="space-y-1 text-xs">
              <span className="text-slate-400">Execution Backend</span>
              <select
                value={pref?.preferredBackend ?? "local"}
                onChange={(e) =>
                  updatePref.mutate({ preferredBackend: e.target.value as "local" | "db_worker" })
                }
                className="w-full rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
              >
                <option value="local">Local Renderer (Desktop / Dev)</option>
                <option value="db_worker">Remote Linux Cloud Worker (DB Lease Queue)</option>
              </select>
            </label>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={Boolean(pref?.lowMemoryMode ?? true)}
              onChange={(e) => updatePref.mutate({ lowMemoryMode: e.target.checked })}
            />
            Low-Memory Mode (recommended for Windows 11 with 8 GB RAM — sequential scene rendering)
          </label>
        </section>

        <section className="rounded-xl border border-white/10 bg-slate-900/60 p-5 space-y-3">
          <h2 className="font-semibold">Saved Workspace Layouts</h2>
          <div className="flex gap-2">
            <input
              value={layoutName}
              onChange={(e) => setLayoutName(e.target.value)}
              className="flex-1 rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
            />
            <button
              type="button"
              onClick={() =>
                saveLayout.mutate({
                  name: layoutName,
                  layoutJson: JSON.stringify({ panels: ["prompt", "preview", "timeline", "inspector"] }),
                })
              }
              className="flex items-center gap-1.5 rounded-md bg-blue-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-blue-500"
            >
              <Check className="h-3.5 w-3.5" /> Save Layout
            </button>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            {(prefQ.data?.layouts ?? []).map((l) => (
              <span key={l.id} className="rounded-full border border-white/10 bg-white/5 px-3 py-1">
                {l.name}
              </span>
            ))}
          </div>
        </section>

        <section className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-5 text-xs text-emerald-200 space-y-2">
          <div className="flex items-center gap-2 font-semibold text-emerald-300">
            <ShieldCheck className="h-4 w-4" /> Strict Zero-AI & Privacy Guarantee
          </div>
          <p>
            No AI models, no AI APIs, no cloud LLM calls, and no unnecessary analytics collection. Site access and optional desktop lock use PBKDF2 password hashing.
          </p>
          <div className="flex items-center gap-1.5 text-slate-300">
            <Lock className="h-3.5 w-3.5" /> Offline operation requires no cloud account on desktop.
          </div>
        </section>
      </div>
    </main>
  );
}
