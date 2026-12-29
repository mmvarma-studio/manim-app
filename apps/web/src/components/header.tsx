import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import {
  Activity,
  BookOpen,
  Film,
  FolderKanban,
  Globe,
  Layers,
  Library,
  Lock,
  Puzzle,
  Settings,
} from "lucide-react";

import { useI18n } from "@/i18n/use-i18n";
import { useTRPC } from "@/utils/trpc";

export default function Header() {
  const trpc = useTRPC();
  const { lang, setLang, t } = useI18n();
  const rendererHealth = useQuery({
    ...trpc.jobs.health.queryOptions(),
    refetchInterval: 15000,
    retry: false,
  });

  const isOnline = rendererHealth.data?.online === true;

  const links = [
    { to: "/studio", label: t.nav.studio, icon: Film },
    { to: "/workspace", label: "Workspace", icon: Film },
    { to: "/projects", label: t.nav.projects, icon: FolderKanban },
    { to: "/library", label: t.nav.library, icon: Library },
    { to: "/batch", label: t.nav.batch, icon: Layers },
    { to: "/performance", label: t.nav.performance, icon: Activity },
    { to: "/plugins", label: t.nav.plugins, icon: Puzzle },
    { to: "/learning", label: t.nav.learning, icon: BookOpen },
    { to: "/settings", label: t.nav.settings, icon: Settings },
  ] as const;

  return (
    <header className="border-b border-white/10 bg-slate-950/95 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center justify-between gap-2 px-4">
        <div className="flex min-w-0 items-center gap-4">
          <Link
            to="/studio"
            className="flex shrink-0 items-center gap-2 font-semibold tracking-tight text-white"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-blue-500/20 text-blue-400 ring-1 ring-blue-400/30">
              <Film className="h-4 w-4" />
            </span>
            <span className="hidden xl:inline">ManimStudio</span>
            <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] font-medium uppercase text-emerald-300">
              {t.badgeNoAi}
            </span>
          </Link>

          <nav className="flex items-center gap-0.5 overflow-x-auto">
            {links.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                className="flex shrink-0 items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs text-slate-300 transition hover:bg-white/5 hover:text-white"
                activeProps={{
                  className:
                    "flex shrink-0 items-center gap-1.5 rounded-md bg-white/10 px-2.5 py-1.5 text-xs font-medium text-white",
                }}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </Link>
            ))}
          </nav>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={() => setLang(lang === "en" ? "te" : "en")}
            className="flex items-center gap-1.5 rounded-md border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs text-slate-200 transition hover:bg-white/10"
            title="Switch Language (English / తెలుగు)"
          >
            <Globe className="h-3.5 w-3.5 text-cyan-400" />
            <span>{lang === "en" ? "EN / తెలుగు" : "తెలుగు / EN"}</span>
          </button>
          <div
            className="hidden items-center gap-2 rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-slate-300 lg:flex"
            title={
              isOnline
                ? `Renderer online (${rendererHealth.data?.activeRenders ?? 0} active)`
                : "Renderer offline — run pnpm dev:all"
            }
          >
            <span
              className={`h-2 w-2 rounded-full ${isOnline ? "bg-emerald-400" : "bg-amber-400"}`}
            />
            <span>{isOnline ? t.common.online : t.common.offline}</span>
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
            className="flex items-center gap-1.5 rounded-md border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-white/10 hover:text-white"
          >
            <Lock className="h-3.5 w-3.5" />
            <span className="hidden md:inline">{t.common.lockWebsite}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
