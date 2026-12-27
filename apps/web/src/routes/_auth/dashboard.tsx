import { Button } from "@manim-app/ui/components/button";
import { useQuery } from "@tanstack/react-query";
import { Link, createFileRoute, redirect } from "@tanstack/react-router";
import { ArrowRight, CheckCircle2, Film, Loader2 } from "lucide-react";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/dashboard")({
  beforeLoad: () => {
    throw redirect({ to: "/studio" });
  },
  component: RouteComponent,
});

function RouteComponent() {
  const { session } = Route.useRouteContext();
  const trpc = useTRPC();
  const jobsQuery = useQuery(trpc.jobs.list.queryOptions({ limit: 10 }));

  const jobs = jobsQuery.data ?? [];
  const completedCount = jobs.filter((j) => j.status === "completed").length;
  const activeCount = jobs.filter((j) =>
    ["queued", "parsing", "planning", "rendering", "encoding"].includes(j.status),
  ).length;

  return (
    <main className="min-h-full bg-slate-950 text-slate-100">
      <div className="mx-auto max-w-5xl px-4 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Welcome, {session?.user.name}</h1>
            <p className="mt-1 text-sm text-slate-400">
              Manage your Text-to-Manim video renders and launch new animations.
            </p>
          </div>
          <Link to="/studio">
            <Button className="gap-2 bg-blue-600 text-white hover:bg-blue-500">
              <Film className="h-4 w-4" />
              Open Studio
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="text-xs text-slate-400">Total Jobs</div>
            <div className="mt-1 text-2xl font-bold text-white">{jobs.length}</div>
          </div>
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex items-center gap-1.5 text-xs text-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Completed MP4s
            </div>
            <div className="mt-1 text-2xl font-bold text-white">{completedCount}</div>
          </div>
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex items-center gap-1.5 text-xs text-cyan-300">
              <Loader2 className={`h-3.5 w-3.5 ${activeCount > 0 ? "animate-spin" : ""}`} />
              Active Renders
            </div>
            <div className="mt-1 text-2xl font-bold text-white">{activeCount}</div>
          </div>
        </div>

        <section className="mt-8 rounded-2xl border border-white/10 bg-slate-900/60 p-5">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-300">
            Recent Generations
          </h2>
          {jobs.length === 0 ? (
            <p className="text-sm text-slate-400">
              No videos generated yet. Head to{" "}
              <Link to="/studio" className="text-blue-400 underline">
                Studio
              </Link>{" "}
              to create your first animation.
            </p>
          ) : (
            <div className="divide-y divide-white/5">
              {jobs.map((job) => (
                <div key={job.id} className="flex items-center justify-between gap-4 py-3 text-sm">
                  <div className="min-w-0">
                    <div className="truncate font-medium text-white">{job.title}</div>
                    <div className="truncate text-xs text-slate-400">{job.prompt}</div>
                  </div>
                  <div className="flex shrink-0 items-center gap-3">
                    <span className="text-xs capitalize text-slate-300">{job.status}</span>
                    {job.downloadUrl && (
                      <a
                        href={job.downloadUrl}
                        className="text-xs font-medium text-emerald-400 hover:underline"
                      >
                        Download MP4
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
