import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { Pause, Play, RefreshCw, Square } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/batch")({
  component: BatchPage,
});

function BatchPage() {
  const trpc = useTRPC();
  const qc = useQueryClient();
  const [name, setName] = useState("Acceptance Batch Run");
  const [preset, setPreset] = useState<"480p15" | "720p30" | "1080p30">("1080p30");
  const [concurrency, setConcurrency] = useState(1);
  const [rawPrompts, setRawPrompts] = useState(
    [
      "Explain 2 + 2 using two groups of apples.",
      "Explain gravity by showing an object falling toward Earth.",
      "Compare the number of boys and girls using a clear animated bar chart.",
    ].join("\n"),
  );

  const listQ = useQuery({ ...trpc.batch.list.queryOptions(), refetchInterval: 4000 });

  const createBatch = useMutation(
    trpc.batch.create.mutationOptions({
      onSuccess: (res) => {
        qc.invalidateQueries({ queryKey: trpc.batch.list.queryKey() });
        toast.success(`Queued ${res.jobIds.length} jobs in durable DB queue`);
      },
    }),
  );

  const updateStatus = useMutation(
    trpc.batch.updateBatchStatus.mutationOptions({
      onSuccess: () => qc.invalidateQueries({ queryKey: trpc.batch.list.queryKey() }),
    }),
  );

  const retryJob = useMutation(
    trpc.batch.retryJob.mutationOptions({
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: trpc.batch.list.queryKey() });
        toast.success("Job requeued");
      },
    }),
  );

  const handleQueue = () => {
    const prompts = rawPrompts
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    if (prompts.length === 0) return;
    createBatch.mutate({ name, prompts, preset, concurrency });
  };

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 text-slate-100">
      <h1 className="text-2xl font-bold">Batch Rendering Queue</h1>
      <p className="mt-1 text-sm text-slate-400">
        Backed by the durable D1/SQLite `render_queue_job` table (no Cloudflare Queues dependency). Sequential rendering (`concurrency = 1`) is default for 8 GB RAM systems.
      </p>

      <section className="mt-6 rounded-xl border border-white/10 bg-slate-900/60 p-5 space-y-3">
        <div className="grid gap-3 md:grid-cols-3">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Batch name"
            className="rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
          />
          <select
            value={preset}
            onChange={(e) => setPreset(e.target.value as typeof preset)}
            className="rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
          >
            <option value="1080p30">1920×1080 · 30 FPS (Default)</option>
            <option value="720p30">1280×720 · 30 FPS</option>
            <option value="480p15">854×480 · 15 FPS (Draft)</option>
          </select>
          <select
            value={concurrency}
            onChange={(e) => setConcurrency(Number(e.target.value))}
            className="rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
          >
            <option value={1}>Sequential (1 job · Low-RAM safe)</option>
            <option value={2}>Concurrency 2</option>
          </select>
        </div>
        <textarea
          rows={5}
          value={rawPrompts}
          onChange={(e) => setRawPrompts(e.target.value)}
          placeholder="One prompt per line..."
          className="w-full rounded-md border border-white/10 bg-slate-950 p-3 text-sm"
        />
        <button
          type="button"
          onClick={handleQueue}
          disabled={createBatch.isPending}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500"
        >
          Queue Batch Jobs
        </button>
      </section>

      <section className="mt-6 space-y-3">
        {(listQ.data?.batches ?? []).map((b) => (
          <div key={b.id} className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-semibold text-white">{b.name}</h3>
                <div className="text-xs text-slate-400">
                  {b.totalItems} items · status: <span className="text-cyan-300">{b.status}</span> · naming: `{b.namingTemplate}`
                </div>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => updateStatus.mutate({ batchId: b.id, status: "queued" })}
                  className="flex items-center gap-1 rounded border border-white/10 px-2.5 py-1 text-xs hover:bg-white/10"
                >
                  <Play className="h-3.5 w-3.5" /> Resume
                </button>
                <button
                  type="button"
                  onClick={() => updateStatus.mutate({ batchId: b.id, status: "paused" })}
                  className="flex items-center gap-1 rounded border border-white/10 px-2.5 py-1 text-xs hover:bg-white/10"
                >
                  <Pause className="h-3.5 w-3.5" /> Pause
                </button>
                <button
                  type="button"
                  onClick={() => updateStatus.mutate({ batchId: b.id, status: "cancelled" })}
                  className="flex items-center gap-1 rounded border border-red-500/20 px-2.5 py-1 text-xs text-red-300 hover:bg-red-500/10"
                >
                  <Square className="h-3.5 w-3.5" /> Cancel
                </button>
              </div>
            </div>
          </div>
        ))}
      </section>

      <section className="mt-6 rounded-xl border border-white/10 bg-slate-900/60 p-4">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-300">
          Durable Queue Items ({listQ.data?.jobs.length ?? 0})
        </h2>
        <div className="divide-y divide-white/5 text-xs">
          {(listQ.data?.jobs ?? []).map((j) => (
            <div key={j.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
              <div className="min-w-0">
                <div className="font-mono text-white">{j.outputName}</div>
                {j.errorMessage && <div className="text-red-300">{j.errorMessage}</div>}
              </div>
              <div className="flex items-center gap-3">
                <span className="rounded bg-white/10 px-2 py-0.5 capitalize">{j.status}</span>
                <span>{j.progress}%</span>
                {(j.status === "failed" || j.status === "cancelled") && (
                  <button
                    type="button"
                    onClick={() => retryJob.mutate({ jobId: j.id })}
                    className="flex items-center gap-1 text-cyan-300 hover:underline"
                  >
                    <RefreshCw className="h-3 w-3" /> Retry
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
