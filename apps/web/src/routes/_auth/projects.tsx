import { DEFAULT_EXPORT_PROFILE, type SceneDslV2 } from "@manim-app/scene-engine";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, createFileRoute } from "@tanstack/react-router";
import { Copy, FolderPlus, Heart, History, Plus, Search, Trash2, Upload } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/projects")({
  component: ProjectsPage,
});

function makeEmptyDsl(title: string, prompt: string, lang: "en" | "te" = "en"): SceneDslV2 {
  return {
    dslVersion: "2.0",
    title,
    prompt,
    language: lang,
    subject: "general_science",
    style: "educational_cartoon",
    defaultEnvironment: "clean_math",
    exportProfile: { ...DEFAULT_EXPORT_PROFILE },
    scenes: [
      {
        id: "s1_intro",
        role: "introduction",
        title: "Introduction",
        description: prompt,
        engine: "manim",
        templateKind: "generic_visual",
        environment: "clean_math",
        durationSec: 3,
        transitionOut: "fade",
        transitionDurationSec: 0.4,
        objects: [
          {
            id: "obj_apple",
            assetId: "apple",
            category: "fruits",
            label: "Apple",
            color: "#EF4444",
            fillOpacity: 0.9,
            strokeWidth: 2,
            transform: { position: [0, 0, 0], rotationDeg: 0, scale: 1, opacity: 1, zIndex: 10 },
            keyframes: [],
            visibleFromSec: 0,
            metadata: {},
          },
        ],
        actions: [],
        camera: { mode: "auto", keyframes: [] },
        narration: prompt || "Welcome to this animation.",
        dialogue: [],
        subtitles: [],
        audioCues: [],
        markers: [],
        mathData: {},
      },
    ],
    relationships: [],
    validation: {
      ok: true,
      fidelity: "exact",
      checks: [],
      warnings: [],
      approximations: [],
      unsupportedParts: [],
    },
    knowledgeVersion: "1.0.0",
    policy: "strict_no_ai",
  };
}

function ProjectsPage() {
  const trpc = useTRPC();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [folderName, setFolderName] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newPrompt, setNewPrompt] = useState("");

  const foldersQ = useQuery(trpc.projects.listFolders.queryOptions());
  const projectsQ = useQuery(
    trpc.projects.list.queryOptions({ search: search || undefined, favoritesOnly }),
  );

  const createFolder = useMutation(
    trpc.projects.createFolder.mutationOptions({
      onSuccess: () => {
        setFolderName("");
        qc.invalidateQueries({ queryKey: trpc.projects.listFolders.queryKey() });
        toast.success("Folder created");
      },
    }),
  );

  const createProject = useMutation(
    trpc.projects.create.mutationOptions({
      onSuccess: () => {
        setNewTitle("");
        setNewPrompt("");
        qc.invalidateQueries({ queryKey: trpc.projects.list.queryKey() });
        toast.success("Project saved with v1 snapshot");
      },
    }),
  );

  const duplicate = useMutation(
    trpc.projects.duplicate.mutationOptions({
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: trpc.projects.list.queryKey() });
        toast.success("Project duplicated");
      },
    }),
  );

  const toggleFav = useMutation(
    trpc.projects.toggleFavorite.mutationOptions({
      onSuccess: () => qc.invalidateQueries({ queryKey: trpc.projects.list.queryKey() }),
    }),
  );

  const remove = useMutation(
    trpc.projects.softDelete.mutationOptions({
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: trpc.projects.list.queryKey() });
        toast.success("Moved to recovery bin");
      },
    }),
  );

  const exportProjectJson = (p: { title: string; dslJson: string }) => {
    const blob = new Blob([p.dslJson], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${p.title.toLowerCase().replace(/[^a-z0-9]+/g, "_")}.manimproj.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 text-slate-100">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Projects & Version History</h1>
          <p className="text-sm text-slate-400">
            Folders, search, favorites, autosave snapshots, recovery, and native `.manimproj.json` export.
          </p>
        </div>
        <Link
          to="/workspace"
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500"
        >
          <Plus className="h-4 w-4" />
          Open Universal Workspace
        </Link>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-[260px_1fr]">
        <aside className="space-y-4 rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <div className="flex gap-2">
            <input
              value={folderName}
              onChange={(e) => setFolderName(e.target.value)}
              placeholder="New folder..."
              className="w-full rounded-md border border-white/10 bg-slate-950 px-2.5 py-1.5 text-xs"
            />
            <button
              type="button"
              onClick={() => folderName.trim() && createFolder.mutate({ name: folderName })}
              className="rounded-md bg-white/10 px-2.5 py-1.5 hover:bg-white/20"
              title="Create folder"
            >
              <FolderPlus className="h-4 w-4" />
            </button>
          </div>
          <div className="space-y-1 text-xs">
            <button
              type="button"
              onClick={() => setFavoritesOnly(false)}
              className={`w-full rounded-md px-2.5 py-1.5 text-left ${!favoritesOnly ? "bg-blue-600/20 text-blue-200" : "text-slate-300 hover:bg-white/5"}`}
            >
              All Projects ({projectsQ.data?.length ?? 0})
            </button>
            <button
              type="button"
              onClick={() => setFavoritesOnly(true)}
              className={`flex w-full items-center gap-1.5 rounded-md px-2.5 py-1.5 text-left ${favoritesOnly ? "bg-amber-500/20 text-amber-200" : "text-slate-300 hover:bg-white/5"}`}
            >
              <Heart className="h-3.5 w-3.5" />
              Favorites
            </button>
            {(foldersQ.data ?? []).map((f) => (
              <div key={f.id} className="flex items-center gap-2 rounded-md px-2.5 py-1.5 text-slate-300">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: f.color }} />
                <span className="truncate">{f.name}</span>
              </div>
            ))}
          </div>
        </aside>

        <section className="space-y-4">
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="grid gap-2 md:grid-cols-[1fr_2fr_auto]">
              <input
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Project title"
                className="rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
              />
              <input
                value={newPrompt}
                onChange={(e) => setNewPrompt(e.target.value)}
                placeholder="Initial prompt (EN or తెలుగు)..."
                className="rounded-md border border-white/10 bg-slate-950 px-3 py-2 text-sm"
              />
              <button
                type="button"
                disabled={!newTitle.trim() || createProject.isPending}
                onClick={() =>
                  createProject.mutate({
                    title: newTitle.trim(),
                    prompt: newPrompt.trim(),
                    dsl: makeEmptyDsl(newTitle.trim(), newPrompt.trim()),
                  })
                }
                className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                Create
              </button>
            </div>
          </div>

          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search projects by title or prompt..."
              className="w-full rounded-lg border border-white/10 bg-slate-900 py-2 pl-9 pr-3 text-sm"
            />
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {(projectsQ.data ?? []).map((p) => (
              <article
                key={p.id}
                className="rounded-xl border border-white/10 bg-slate-900/60 p-4 transition hover:border-blue-500/40"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate font-semibold text-white">{p.title}</h3>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-400">
                      {p.prompt || "Empty scene project"}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => toggleFav.mutate({ id: p.id, isFavorite: !p.isFavorite })}
                    className={`rounded p-1 ${p.isFavorite ? "text-amber-400" : "text-slate-500 hover:text-slate-300"}`}
                  >
                    <Heart className="h-4 w-4" fill={p.isFavorite ? "currentColor" : "none"} />
                  </button>
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                  <span className="rounded bg-white/5 px-2 py-0.5">{p.style}</span>
                  <span className="rounded bg-white/5 px-2 py-0.5">{p.environment}</span>
                  <span className="flex items-center gap-1 rounded bg-white/5 px-2 py-0.5">
                    <History className="h-3 w-3" /> v{p.activeVersion}
                  </span>
                  <span className="rounded bg-emerald-500/10 px-2 py-0.5 text-emerald-300">
                    {p.language.toUpperCase()}
                  </span>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => exportProjectJson(p)}
                    className="flex items-center gap-1 rounded-md border border-white/10 px-2.5 py-1 text-xs hover:bg-white/10"
                  >
                    <Upload className="h-3.5 w-3.5" /> Export `.manimproj.json`
                  </button>
                  <button
                    type="button"
                    onClick={() => duplicate.mutate({ id: p.id })}
                    className="flex items-center gap-1 rounded-md border border-white/10 px-2.5 py-1 text-xs hover:bg-white/10"
                  >
                    <Copy className="h-3.5 w-3.5" /> Duplicate
                  </button>
                  <button
                    type="button"
                    onClick={() => remove.mutate({ id: p.id, deleted: true })}
                    className="flex items-center gap-1 rounded-md border border-red-500/20 px-2.5 py-1 text-xs text-red-300 hover:bg-red-500/10"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Delete
                  </button>
                </div>
              </article>
            ))}
          </div>
          {(projectsQ.data ?? []).length === 0 && (
            <div className="rounded-xl border border-dashed border-white/10 p-10 text-center text-sm text-slate-400">
              No projects yet. Create one above or plan a prompt in Universal Workspace.
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
