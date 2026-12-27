import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { Film, Lock } from "lucide-react";

import { useTRPC } from "@/utils/trpc";

export default function Header() {
  const trpc = useTRPC();
  const rendererHealth = useQuery({
    ...trpc.jobs.health.queryOptions(),
    refetchInterval: 15000,
    retry: false,
  });

  const isOnline = rendererHealth.data?.online === true;

  const links = [{ to: "/studio", label: "Studio", icon: Film }] as const;

  return (
    <header className="border-b border-white/10 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
        <div className="flex items-center gap-6">
          <Link
            to="/studio"
            className="flex items-center gap-2 font-semibold tracking-tight text-white"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-blue-500/20 text-blue-400 ring-1 ring-blue-400/30">
              <Film className="h-4 w-4" />
            </span>
            <span>ManimStudio</span>
            <span className="hidden rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] font-medium uppercase text-emerald-300 sm:inline">
              No-AI
            </span>
          </Link>

          <nav className="flex items-center gap-1">
            {links.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                className="flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm text-slate-300 transition hover:bg-white/5 hover:text-white"
                activeProps={{
                  className:
                    "flex items-center gap-1.5 rounded-md bg-white/10 px-3 py-1.5 text-sm font-medium text-white",
                }}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </Link>
            ))}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          <div
            className="hidden items-center gap-2 rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-slate-300 sm:flex"
            title={
              isOnline
                ? `Renderer online (${rendererHealth.data?.activeRenders ?? 0} active)`
                : "Renderer offline — run pnpm dev:all"
            }
          >
            <span
              className={`h-2 w-2 rounded-full ${isOnline ? "bg-emerald-400" : "bg-amber-400"}`}
            />
            <span>{isOnline ? "Renderer Online" : "Renderer Offline"}</span>
          </div>
          <button
            type="button"
            onClick={async () => {
              await fetch("/api/site-access/logout", {
                method: "POST",
                credentials: "include",
              });
              window.location.assign("/unlock");
            }}
            className="flex items-center gap-1.5 rounded-md border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-white/10 hover:text-white"
          >
            <Lock className="h-3.5 w-3.5" />
            Lock Website
          </button>
        </div>
      </div>
    </header>
  );
}
