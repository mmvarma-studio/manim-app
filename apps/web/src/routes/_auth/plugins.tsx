import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { ShieldAlert, ShieldCheck, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/plugins")({
  component: PluginsPage,
});

const SAMPLE_MANIFEST = JSON.stringify(
  {
    id: "telugu-astronomy-pack",
    name: "Telugu Astronomy Pack",
    version: "1.0.0",
    type: "knowledge_pack",
    policy: "strict_no_ai",
    permissions: ["knowledge:read", "assets:register"],
  },
  null,
  2,
);

function PluginsPage() {
  const trpc = useTRPC();
  const qc = useQueryClient();
  const [manifestText, setManifestText] = useState(SAMPLE_MANIFEST);
  const [pySource, setPySource] = useState("");
  const [explicitApproval, setExplicitApproval] = useState(false);
  const [lastResult, setLastResult] = useState<{ ok?: boolean; errors?: string[]; warnings?: string[] } | null>(null);

  const listQ = useQuery({ ...trpc.plugins.list.queryOptions(), retry: false });

  const installMut = useMutation(
    trpc.plugins.validateAndInstall.mutationOptions({
      onSuccess: (res) => {
        setLastResult(res);
        if (res.ok) {
          qc.invalidateQueries({ queryKey: trpc.plugins.list.queryKey() });
          toast.success("Plugin validated and installed");
        } else if ("errors" in res && res.errors.length) {
          toast.error("Plugin blocked by policy/validation");
        }
      },
    }),
  );

  const toggleMut = useMutation(
    trpc.plugins.toggle.mutationOptions({
      onSuccess: () => qc.invalidateQueries({ queryKey: trpc.plugins.list.queryKey() }),
    }),
  );

  const removeMut = useMutation(
    trpc.plugins.remove.mutationOptions({
      onSuccess: () => qc.invalidateQueries({ queryKey: trpc.plugins.list.queryKey() }),
    }),
  );

  const handleInstall = () => {
    try {
      const parsed = JSON.parse(manifestText) as Record<string, unknown>;
      installMut.mutate({
        manifest: parsed,
        pythonSource: pySource.trim() || undefined,
        explicitApproval,
      });
    } catch {
      toast.error("Invalid JSON manifest");
    }
  };

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 text-slate-100">
      <h1 className="text-2xl font-bold">Plugin Manager & Security Guard</h1>
      <p className="mt-1 text-sm text-slate-400">
        Declarative JSON/SVG packs run on web & desktop. Custom Python scripts require explicit approval + SHA-256 hash pinning + AST static scan and are{" "}
        <strong className="text-amber-300">
          {listQ.data?.customPythonAllowed ? "enabled (local desktop)" : "disabled on this worker"}
        </strong>.
      </p>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <section className="space-y-3 rounded-xl border border-white/10 bg-slate-900/60 p-5">
          <h2 className="font-semibold">Validate & Install Plugin Pack</h2>
          <textarea
            rows={10}
            value={manifestText}
            onChange={(e) => setManifestText(e.target.value)}
            className="w-full rounded-md border border-white/10 bg-slate-950 p-3 font-mono text-xs"
          />
          <textarea
            rows={4}
            value={pySource}
            onChange={(e) => setPySource(e.target.value)}
            placeholder="Optional Python script (scanned via AST; blocked on cloud workers & AI/subprocess imports)..."
            className="w-full rounded-md border border-white/10 bg-slate-950 p-3 font-mono text-xs"
          />
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={explicitApproval}
              onChange={(e) => setExplicitApproval(e.target.checked)}
            />
            I explicitly approve running this plugin under declared permissions (strictly no-AI).
          </label>
          <button
            type="button"
            onClick={handleInstall}
            disabled={installMut.isPending}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500"
          >
            Validate & Install
          </button>

          {lastResult && (
            <div className={`rounded-lg border p-3 text-xs ${lastResult.ok ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200" : "border-red-500/30 bg-red-500/10 text-red-200"}`}>
              <div className="flex items-center gap-1.5 font-semibold">
                {lastResult.ok ? <ShieldCheck className="h-4 w-4" /> : <ShieldAlert className="h-4 w-4" />}
                {lastResult.ok ? "Passed Zero-AI & Security Scan" : "Blocked / Needs Approval"}
              </div>
              {(lastResult.errors ?? []).map((e) => (
                <div key={e} className="mt-1">• {e}</div>
              ))}
              {(lastResult.warnings ?? []).map((w) => (
                <div key={w} className="mt-1 text-amber-200">⚠ {w}</div>
              ))}
            </div>
          )}
        </section>

        <section className="space-y-3 rounded-xl border border-white/10 bg-slate-900/60 p-5">
          <h2 className="font-semibold">Installed Plugins ({listQ.data?.installed.length ?? 0})</h2>
          <div className="space-y-2">
            {(listQ.data?.installed ?? []).map((p) => (
              <div key={p.id} className="flex items-center justify-between gap-2 rounded-lg border border-white/10 bg-slate-950/70 p-3 text-xs">
                <div>
                  <div className="font-semibold text-white">{p.name} <span className="text-slate-400">v{p.version}</span></div>
                  <div className="font-mono text-[10px] text-slate-500">sha256: {p.sha256.slice(0, 16)}…</div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => toggleMut.mutate({ id: p.id, enabled: !p.enabled })}
                    className={`rounded px-2.5 py-1 ${p.enabled ? "bg-emerald-500/20 text-emerald-300" : "bg-white/10 text-slate-300"}`}
                  >
                    {p.enabled ? "Enabled" : "Disabled"}
                  </button>
                  <button
                    type="button"
                    onClick={() => removeMut.mutate({ id: p.id })}
                    className="rounded p-1.5 text-red-400 hover:bg-red-500/10"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
            {(listQ.data?.installed ?? []).length === 0 && (
              <p className="text-xs text-slate-400">No external plugins installed yet. All core packs are built in offline.</p>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
