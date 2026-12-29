import { useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { AlertTriangle, CheckCircle2, Cpu, HardDrive, MemoryStick, XCircle } from "lucide-react";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/performance")({
  component: PerformancePage,
});

function PerformancePage() {
  const trpc = useTRPC();
  const q = useQuery({ ...trpc.telemetry.metrics.queryOptions(), refetchInterval: 5000, retry: false });

  const sys = q.data?.system as
    | {
        cpuPercent?: number;
        cpuCount?: number;
        ramUsedGb?: number;
        ramTotalGb?: number;
        ramPercent?: number;
        diskFreeGb?: number;
        diskTotalGb?: number;
        diskUsedPercent?: number;
        lowMemoryRecommended?: boolean;
        warnings?: string[];
      }
    | null
    | undefined;

  const deps = q.data?.deps as
    | { checks?: Record<string, { available: boolean; optional?: boolean; version?: string }> }
    | null
    | undefined;

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 text-slate-100">
      <h1 className="text-2xl font-bold">Performance & Diagnostics Dashboard</h1>
      <p className="mt-1 text-sm text-slate-400">
        Live CPU, RAM, disk, queue health, and dependency checks optimized for Windows 11 8 GB RAM machines (no GPU required).
      </p>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Cpu className="h-4 w-4 text-blue-400" /> CPU Usage
          </div>
          <div className="mt-2 text-2xl font-bold">{sys ? `${sys.cpuPercent ?? 0}%` : "Offline"}</div>
          <div className="text-xs text-slate-500">{sys?.cpuCount ?? "-"} logical cores</div>
        </div>
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <MemoryStick className="h-4 w-4 text-emerald-400" /> RAM Usage
          </div>
          <div className="mt-2 text-2xl font-bold">
            {sys ? `${sys.ramUsedGb ?? 0} / ${sys.ramTotalGb ?? 0} GB` : "Offline"}
          </div>
          <div className="text-xs text-slate-500">
            {sys?.lowMemoryRecommended ? "Low-Memory mode recommended" : `${sys?.ramPercent ?? 0}% used`}
          </div>
        </div>
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <HardDrive className="h-4 w-4 text-amber-400" /> Disk Free
          </div>
          <div className="mt-2 text-2xl font-bold">{sys ? `${sys.diskFreeGb ?? 0} GB` : "Offline"}</div>
          <div className="text-xs text-slate-500">of {sys?.diskTotalGb ?? "-"} GB</div>
        </div>
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <div className="text-xs text-slate-400">Active Queue Jobs</div>
          <div className="mt-2 text-2xl font-bold">{q.data?.activeQueueCount ?? 0}</div>
          <div className="text-xs text-slate-500">Durable DB queue</div>
        </div>
      </div>

      {(sys?.warnings ?? []).length > 0 && (
        <div className="mt-4 space-y-2">
          {(sys?.warnings ?? []).map((w) => (
            <div key={w} className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
              <AlertTriangle className="h-4 w-4" /> {w}
            </div>
          ))}
        </div>
      )}

      <section className="mt-6 rounded-xl border border-white/10 bg-slate-900/60 p-5">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-300">
          Runtime Dependency Audit
        </h2>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(deps?.checks ?? {}).map(([key, info]) => (
            <div key={key} className="flex items-center justify-between rounded-lg border border-white/5 bg-slate-950/60 px-3 py-2 text-xs">
              <span className="font-mono text-white">
                {key} {info.optional ? "(optional)" : ""}
              </span>
              {info.available ? (
                <span className="flex items-center gap-1 text-emerald-400">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Ready
                </span>
              ) : (
                <span className={`flex items-center gap-1 ${info.optional ? "text-amber-300" : "text-red-400"}`}>
                  <XCircle className="h-3.5 w-3.5" /> {info.optional ? "Fallback" : "Missing"}
                </span>
              )}
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
