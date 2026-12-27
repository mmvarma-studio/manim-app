import {
  RENDER_PRESETS,
  type Category,
  type RenderPresetId,
} from "@manim-app/scene-engine";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import {
  AlertCircle,
  ArrowUp,
  Check,
  CheckCircle2,
  Clock,
  Download,
  Film,
  Layers,
  Loader2,
  Lock,
  Menu,
  Plus,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  Video,
  X,
  XCircle,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";

import { BrowserVideoPlayer } from "@/components/browser-video-player";
import { buildVisualStory } from "@/lib/visual-renderer/planner";
import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/studio")({
  component: StudioPage,
});

const MATRICES_16_SCENE_SAMPLE = `# VIDEO TITLE
MATRICES – Complete Mathematics Explanation

# SCENE 1: INTRODUCTION TO MATRICES
Show numbers 1, 2, 3, 4, 5, 6 organized into A = [[1, 2, 3], [4, 5, 6]].

# SCENE 2: UNDERSTANDING ROWS AND COLUMNS
Display A = [[1, 2, 3], [4, 5, 6]] and highlight each row and column.

# SCENE 3: ORDER OR DIMENSION OF A MATRIX
Order of A = [[1, 2, 3], [4, 5, 6]] is 2 × 3.

# SCENE 4: ELEMENTS OF A MATRIX
Display A = [[10, 20, 30], [40, 50, 60]] and point to each element a(i,j).

# SCENE 5: TYPES OF MATRICES
Row, Column, Rectangular, Square, Zero, Diagonal, and Identity matrices.

# SCENE 6: EQUALITY OF MATRICES
Compare A = [[1, 2], [3, 4]], B = [[1, 2], [3, 4]], and C = [[1, 2], [3, 5]].

# SCENE 7: MATRIX ADDITION
A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]

# SCENE 8: MATRIX SUBTRACTION
A = [[8, 6], [5, 9]]
B = [[3, 2], [1, 4]]

# SCENE 9: SCALAR MULTIPLICATION
Multiply A = [[1, 2], [3, 4]] by scalar 3.

# SCENE 10: TRANSPOSE OF A MATRIX
A = [[1, 2, 3], [4, 5, 6]]

# SCENE 11: MATRIX MULTIPLICATION
A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]

# SCENE 12: DETERMINANT OF A 2 × 2 MATRIX
A = [[2, 3], [1, 4]]

# SCENE 13: INVERSE OF A 2 × 2 MATRIX
A = [[2, 1], [1, 1]]

# SCENE 14: REAL-WORLD APPLICATIONS
Student marks matrix and 2D graphics transform.

# SCENE 15: PRACTICE QUESTIONS
3 step-by-step practice questions with answers.

# SCENE 16: FINAL SUMMARY
Review all matrix concepts and closing takeaway.`;

const GRAPHS_11_SCENE_SAMPLE = `# Create a Complete Animated Mathematics Lesson: Understanding Graphs and Charts

## Scene 1: Introduction to Graphs
Show colorful fruits, books, and balls organized into visual data.

## Scene 2: Understanding Data
- Apple: 8 students
- Banana: 5 students
- Orange: 6 students
- Mango: 10 students

## Scene 3: Bar Graph
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 4: Horizontal Bar Graph
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 5: Line Graph
| Time | Temperature |
|---|---:|
| 8 AM | 20°C |
| 10 AM | 24°C |
| 12 PM | 30°C |
| 2 PM | 32°C |
| 4 PM | 28°C |
| 6 PM | 23°C |

## Scene 6: Pie Chart
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 7: Pictograph
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 8: Comparing Graph Types
Compare Bar, Line, Pie, and Pictograph.

## Scene 9: Reading and Interpreting Graphs
Most popular, least popular, Apple + Orange, Mango percentage.

## Scene 10: Interactive Practice Questions
Red/Blue/Green balls, plant growth, cricket percentage.

## Scene 11: Final Summary
Graphs turn numbers into visual information.`;

const DAY_AT_SCHOOL_10_SCENE_SAMPLE = `# VIDEO TITLE
A Day at School – Learning Mathematics Through Real-World Objects

# SCENE 1: ADDITION USING APPLES
Explain addition using 2 apples plus 2 apples. Show 2 + 2 = 4.

# SCENE 2: SUBTRACTION USING BALLS
Explain subtraction using 5 balls and remove 2 balls. Show 5 - 2 = 3.

# SCENE 3: MULTIPLICATION USING BASKETS
Explain multiplication using 3 baskets with 4 apples in each basket. Show 3 × 4 = 12.

# SCENE 4: DIVISION USING CHOCOLATES AND CHILDREN
Explain division sharing 12 chocolates equally among 3 children. Show 12 ÷ 3 = 4.

# SCENE 5: BOYS VS GIRLS BAR GRAPH
Compare 10 boys and 6 girls in a classroom using a bar graph.

# SCENE 6: CAR SPEED LINE GRAPH
Show a car moving along a road and plot its speed line graph:
| Time | Speed |
|---|---:|
| 8 AM | 20 |
| 9 AM | 30 |
| 10 AM | 50 |
| 11 AM | 40 |
| 12 PM | 60 |

# SCENE 7: FAVORITE FRUITS PIE CHART
Show favorite fruits in a pie chart:
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

# SCENE 8: PIZZA FRACTIONS
Explain fractions using a pizza divided into equal halves and quarters: 1/2 = 2/4 = 50%.

# SCENE 9: RECTANGULAR GARDEN AREA AND PERIMETER
Explain area and perimeter of a rectangular garden measuring 8 m × 5 m.

# SCENE 10: STUDENT MARKS AND STATISTICS
Show student marks and calculate highest, lowest, total, and average:
- Amit: 75
- Priya: 90
- Raj: 65
- Neha: 85
- Sam: 80`;

const QUICK_CHIPS = [
  { label: "★ A Day at School (10 scenes)", prompt: DAY_AT_SCHOOL_10_SCENE_SAMPLE },
  { label: "★ Graphs & Charts (11 scenes)", prompt: GRAPHS_11_SCENE_SAMPLE },
  { label: "★ MATRICES (16 scenes)", prompt: MATRICES_16_SCENE_SAMPLE },
  { label: "Math · Addition (apples)", prompt: "Explain addition using apples." },
  { label: "Physics · Newton's 3rd Law", prompt: "Explain Newton's third law using a rocket." },
  { label: "Physics · Electric Circuit", prompt: "How does an electric circuit work?" },
  { label: "Physics · Car Speed Graph", prompt: "Explain how a car's speed changes over time." },
  { label: "Chem · Atom Structure", prompt: "Explain the structure of an atom." },
  { label: "Chem · Water Formation (H₂O)", prompt: "How are water molecules formed?" },
  { label: "Chem · Ionic vs Covalent", prompt: "Explain ionic and covalent bonding." },
  { label: "Bio · Photosynthesis", prompt: "Explain photosynthesis." },
  { label: "Bio · Human Heart", prompt: "Show how the human heart pumps blood." },
  { label: "CS · Binary Addition", prompt: "Explain binary addition." },
  { label: "CS · CPU Processor", prompt: "Explain the working of a computer processor." },
  { label: "Geo · Water Cycle", prompt: "Show the water cycle." },
] as const;

const ACTIVE_STATUSES = new Set([
  "queued",
  "analyzing",
  "parsing",
  "planning",
  "generating",
  "rendering",
  "encoding",
  "uploading",
]);

const STEP_LABELS = [
  { id: 1, title: "Analyzing", desc: "Reading prompt & structure" },
  { id: 2, title: "Planning", desc: "Building scene plan" },
  { id: 3, title: "Generating", desc: "Compiling Manim code" },
  { id: 4, title: "Rendering", desc: "Rendering MP4 frames" },
  { id: 5, title: "Completed", desc: "Video ready to play" },
] as const;

function statusToStep(status: string): number {
  switch (status) {
    case "queued":
    case "analyzing":
    case "parsing":
      return 1;
    case "planning":
      return 2;
    case "generating":
      return 3;
    case "rendering":
    case "encoding":
    case "uploading":
      return 4;
    case "completed":
      return 5;
    default:
      return 1;
  }
}

function detectSceneCount(text: string): number {
  const matches = text.match(/^\s*#{0,3}\s*SCENE\s+\d+\s*[:\-–]/gim);
  return matches && matches.length >= 2 ? Math.min(25, matches.length) : 1;
}

function formatShortDate(date: Date | string): string {
  const d = new Date(date);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function StudioPage() {
  const { session } = Route.useRouteContext();
  const trpc = useTRPC();
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [promptExpanded, setPromptExpanded] = useState(false);
  const [visualPlanOpen, setVisualPlanOpen] = useState(false);

  const [prompt, setPrompt] = useState("");
  const [category, setCategory] = useState<Category | "auto">("auto");
  const [preset, setPreset] = useState<RenderPresetId>("480p15");
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [selectedSceneId, setSelectedSceneId] = useState<string | null>(null);

  const detectedScenes = useMemo(() => detectSceneCount(prompt), [prompt]);

  const rendererHealth = useQuery({
    ...trpc.jobs.health.queryOptions(),
    refetchInterval: 15000,
    retry: false,
  });

  const listQuery = useQuery({
    ...trpc.jobs.list.queryOptions({ limit: 40 }),
    refetchInterval: (query) => {
      const data = query.state.data;
      return data?.some((j) => ACTIVE_STATUSES.has(j.status)) ? 1500 : false;
    },
  });

  const activeJobQuery = useQuery({
    ...trpc.jobs.get.queryOptions({ id: selectedJobId ?? "" }),
    enabled: Boolean(selectedJobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ACTIVE_STATUSES.has(status) ? 1500 : false;
    },
  });

  const scenesQuery = useQuery({
    ...trpc.jobs.scenes.queryOptions({ id: selectedJobId ?? "" }),
    enabled: Boolean(selectedJobId),
    refetchInterval: () => {
      const st = activeJobQuery.data?.status;
      return st && ACTIVE_STATUSES.has(st) ? 2000 : false;
    },
  });

  useEffect(() => {
    setSelectedSceneId(null);
    setPromptExpanded(false);
    setVisualPlanOpen(false);
  }, [selectedJobId]);

  const createMutation = useMutation(
    trpc.jobs.create.mutationOptions({
      onSuccess: (job) => {
        setSelectedJobId(job.id);
        setSelectedSceneId(null);
        setPrompt("");
        setSettingsOpen(false);
        toast.success("Generation started!");
        void queryClient.invalidateQueries({ queryKey: trpc.jobs.list.queryKey() });
      },
      onError: (err) => toast.error(err.message),
    }),
  );

  const cancelMutation = useMutation(
    trpc.jobs.cancel.mutationOptions({
      onSuccess: () => {
        toast.info("Generation cancelled.");
        void queryClient.invalidateQueries({ queryKey: trpc.jobs.list.queryKey() });
        void queryClient.invalidateQueries({ queryKey: trpc.jobs.get.queryKey() });
      },
    }),
  );

  const deleteMutation = useMutation(
    trpc.jobs.delete.mutationOptions({
      onSuccess: (_res, vars) => {
        if (selectedJobId === vars.id) {
          setSelectedJobId(null);
        }
        toast.success("Deleted.");
        void queryClient.invalidateQueries({ queryKey: trpc.jobs.list.queryKey() });
      },
    }),
  );

  const jobs = listQuery.data ?? [];
  const selectedJob =
    activeJobQuery.data ?? jobs.find((j) => j.id === selectedJobId) ?? null;
  const isSelectedActive = selectedJob ? ACTIVE_STATUSES.has(selectedJob.status) : false;
  const scenes = scenesQuery.data ?? [];
  const completedScenesCount = scenes.filter((s) => s.status === "completed").length;
  const currentStep = selectedJob ? statusToStep(selectedJob.status) : 1;

  const activePlayerSrc =
    selectedSceneId && selectedJob
      ? `/api/videos/${selectedJob.id}?scene=${encodeURIComponent(selectedSceneId)}`
      : selectedJob?.videoUrl ?? null;

  const visualStory = useMemo(() => {
    if (!selectedJob || selectedJob.status !== "completed" || activePlayerSrc) {
      return null;
    }
    return buildVisualStory(selectedJob.prompt, {
      title: selectedJob.title,
      width: selectedJob.width || 1280,
      height: selectedJob.height || 720,
      fps: selectedJob.fps || 30,
    });
  }, [
    selectedJob?.id,
    selectedJob?.prompt,
    selectedJob?.title,
    selectedJob?.width,
    selectedJob?.height,
    selectedJob?.fps,
    selectedJob?.status,
    activePlayerSrc,
  ]);

  const isRendererOnline = rendererHealth.data?.online === true;
  const userName = session?.user.name ?? "ManimStudio";
  const userInitial = userName.charAt(0).toUpperCase();

  const handleNewVideo = () => {
    setSelectedJobId(null);
    setSelectedSceneId(null);
    setPrompt("");
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  const handleGenerate = (overridePrompt?: string) => {
    const text = (overridePrompt ?? prompt).trim();
    if (!text) return;
    setSelectedJobId(null);
    setSelectedSceneId(null);
    createMutation.mutate({
      prompt: text,
      category: category === "auto" ? undefined : category,
      preset,
    });
  };

  const handleLockWebsite = async () => {
    await fetch("/api/site-access/logout", {
      method: "POST",
      credentials: "include",
    });
    window.location.assign("/unlock");
  };

  return (
    <div className="flex h-svh w-full overflow-hidden bg-[#09090B] text-zinc-100">
      {/* Left Collapsible History Sidebar */}
      <aside
        className={`flex h-full shrink-0 flex-col border-r border-white/[0.07] bg-[#0F0F14] transition-all duration-200 ${
          sidebarOpen ? "w-[264px]" : "w-0 overflow-hidden border-r-0"
        }`}
      >
        <div className="flex items-center justify-between px-3 pt-3 pb-2">
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded-lg p-1.5 text-zinc-400 transition hover:bg-white/5 hover:text-white"
            title="Collapse sidebar"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="flex items-center gap-1.5 text-xs font-semibold tracking-tight text-zinc-300">
            <Film className="h-3.5 w-3.5 text-violet-400" />
            ManimStudio
          </span>
        </div>

        <div className="px-3 py-1.5">
          <button
            type="button"
            onClick={handleNewVideo}
            className="flex w-full items-center gap-2 rounded-xl border border-white/[0.07] bg-white/[0.03] px-3 py-2.5 text-sm font-medium text-zinc-200 transition hover:bg-white/[0.08] hover:text-white"
          >
            <Plus className="h-4 w-4 text-violet-400" />
            New video
          </button>
        </div>

        <div className="mt-3 flex items-center gap-1.5 px-4 pb-2 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
          <Clock className="h-3 w-3" />
          Recent
        </div>

        <div className="flex-1 space-y-1.5 overflow-y-auto px-2.5 pb-3">
          {jobs.length === 0 ? (
            <div className="px-2 py-6 text-center text-xs text-zinc-500">
              No videos yet. Enter a prompt below!
            </div>
          ) : (
            jobs.map((job) => {
              const isSelected = selectedJobId === job.id;
              const isActive = ACTIVE_STATUSES.has(job.status);
              return (
                <div
                  key={job.id}
                  className={`group relative rounded-xl border transition ${
                    isSelected
                      ? "border-violet-500/60 bg-violet-500/15"
                      : "border-white/[0.06] bg-white/[0.02] hover:border-white/[0.12] hover:bg-white/[0.05]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedJobId(job.id)}
                    className="w-full px-3 py-2.5 text-left"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="line-clamp-1 text-xs font-medium text-zinc-100">
                        {job.title}
                      </span>
                      {isActive ? (
                        <Loader2 className="mt-0.5 h-3.5 w-3.5 shrink-0 animate-spin text-violet-400" />
                      ) : (
                        <Video
                          className={`mt-0.5 h-3.5 w-3.5 shrink-0 ${
                            job.status === "completed" ? "text-violet-400" : "text-zinc-500"
                          }`}
                        />
                      )}
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-[10px] text-zinc-500">
                      <span className="capitalize">
                        {job.status === "completed" && job.durationSec
                          ? `${job.durationSec.toFixed(0)}s · ${job.preset}`
                          : job.status}
                      </span>
                      <span className="transition group-hover:opacity-0">
                        {formatShortDate(job.createdAt)}
                      </span>
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteMutation.mutate({ id: job.id });
                    }}
                    title="Delete video"
                    className="absolute right-1.5 bottom-1.5 hidden rounded p-1 text-zinc-500 hover:bg-red-500/20 hover:text-red-300 group-hover:block"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              );
            })
          )}
        </div>

        {/* Bottom User Profile Bar */}
        <div className="relative border-t border-white/[0.07] p-2.5">
          {userMenuOpen && (
            <div className="absolute right-2.5 bottom-14 left-2.5 z-20 rounded-xl border border-white/10 bg-[#18181F] p-1.5 shadow-2xl">
              <button
                type="button"
                onClick={handleLockWebsite}
                className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs text-zinc-200 hover:bg-white/5"
              >
                <Lock className="h-3.5 w-3.5" />
                Lock Website
              </button>
            </div>
          )}

          <button
            type="button"
            onClick={() => setUserMenuOpen((o) => !o)}
            className="flex w-full items-center gap-2.5 rounded-xl px-2 py-1.5 transition hover:bg-white/5"
          >
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-violet-600 to-indigo-600 text-xs font-semibold text-white">
              {userInitial}
            </span>
            <div className="min-w-0 flex-1 text-left">
              <div className="truncate text-xs font-medium text-zinc-100">{userName}</div>
              <div className="truncate text-[10px] text-zinc-500">
                {session?.user.email ?? "Protected Workspace"}
              </div>
            </div>
          </button>
        </div>
      </aside>

      {/* Main Full-Viewport Canvas */}
      <div className="relative flex min-w-0 flex-1 flex-col bg-[radial-gradient(ellipse_at_top,_rgba(124,58,237,0.10),_transparent_55%)]">
        {/* Minimal Corner Top Bar */}
        <div className="flex h-12 shrink-0 items-center justify-between px-4">
          <div>
            {!sidebarOpen && (
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                className="rounded-lg p-1.5 text-zinc-400 transition hover:bg-white/5 hover:text-white"
                title="Open history sidebar"
              >
                <Menu className="h-5 w-5" />
              </button>
            )}
          </div>
          <div className="flex items-center gap-2 rounded-full border border-white/[0.08] bg-white/[0.03] px-3 py-1 text-[11px] text-zinc-300">
            <span
              className={`h-2 w-2 rounded-full ${isRendererOnline ? "bg-emerald-400" : "bg-amber-400"}`}
            />
            {isRendererOnline ? "Renderer Online" : "Renderer Offline"}
          </div>
        </div>

        {/* Scrollable Central Visual Stage */}
        <div className="flex-1 overflow-y-auto px-4 pb-6">
          {!selectedJob ? (
            <div className="mx-auto flex h-full max-w-3xl flex-col items-center justify-center py-8 text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-600/20 text-violet-400 ring-1 ring-violet-500/30">
                <Sparkles className="h-6 w-6" />
              </div>
              <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">
                What do you want to animate?
              </h1>
              <p className="mt-2.5 max-w-lg text-sm text-zinc-400">
                Enter any simple topic or paste a full multi-scene script. Deterministic Manim
                rendering — zero AI, real downloadable MP4 videos.
              </p>

              <div className="mt-7 flex flex-wrap justify-center gap-2">
                {QUICK_CHIPS.map((chip) => (
                  <button
                    key={chip.label}
                    type="button"
                    onClick={() => handleGenerate(chip.prompt)}
                    disabled={createMutation.isPending}
                    className={`rounded-full border px-3.5 py-1.5 text-xs transition ${
                      chip.label.startsWith("★")
                        ? "border-violet-500/50 bg-violet-500/15 font-medium text-violet-200 hover:bg-violet-500/25"
                        : "border-white/10 bg-white/[0.04] text-zinc-300 hover:border-white/20 hover:bg-white/[0.08] hover:text-white"
                    }`}
                  >
                    {chip.label}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto flex max-w-5xl flex-col gap-5 pt-2">
              {/* Right-aligned Violet Prompt Bubble (matches reference screenshot) */}
              <div className="flex justify-end">
                <div className="max-w-2xl rounded-2xl rounded-tr-sm bg-gradient-to-r from-violet-600 to-indigo-600 px-4 py-2.5 text-sm text-white shadow-lg shadow-violet-950/40">
                  <p className={promptExpanded ? "whitespace-pre-wrap text-xs" : "line-clamp-3"}>
                    {selectedJob.prompt}
                  </p>
                  {selectedJob.prompt.length > 220 && (
                    <button
                      type="button"
                      onClick={() => setPromptExpanded((p) => !p)}
                      className="mt-1 text-[11px] font-medium text-violet-100/90 underline hover:text-white"
                    >
                      {promptExpanded ? "Show less" : "Show full script"}
                    </button>
                  )}
                </div>
              </div>

              {/* 5-Step Horizontal Progress Stepper Card (matches reference screenshot) */}
              {(isSelectedActive || selectedJob.status === "failed" || selectedJob.status === "cancelled") && (
                <div className="mx-auto w-full max-w-3xl rounded-2xl border border-white/[0.08] bg-[#14141B]/95 p-5 shadow-2xl">
                  <div className="mb-4 flex items-center justify-between text-xs">
                    <span className="font-medium text-zinc-200">
                      {isSelectedActive
                        ? scenes.length > 1
                          ? `Rendering Scene ${Math.min(completedScenesCount + 1, scenes.length)} of ${scenes.length}`
                          : `${selectedJob.status.charAt(0).toUpperCase() + selectedJob.status.slice(1)}...`
                        : `Generation ${selectedJob.status}`}
                    </span>
                    <span className="font-mono text-violet-300">{selectedJob.progress}%</span>
                  </div>

                  <div className="relative grid grid-cols-5 gap-2">
                    <div className="absolute top-3.5 right-[10%] left-[10%] h-[2px] bg-white/10" />
                    {STEP_LABELS.map((step) => {
                      const done = currentStep > step.id || selectedJob.status === "completed";
                      const active = currentStep === step.id && isSelectedActive;
                      return (
                        <div key={step.id} className="relative z-10 flex flex-col items-center text-center">
                          <div
                            className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold transition ${
                              done
                                ? "bg-emerald-500 text-white"
                                : active
                                  ? "bg-violet-600 text-white ring-4 ring-violet-500/25"
                                  : "bg-zinc-800 text-zinc-400"
                            }`}
                          >
                            {done ? (
                              <Check className="h-3.5 w-3.5" />
                            ) : active ? (
                              <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            ) : (
                              step.id
                            )}
                          </div>
                          <div
                            className={`mt-2 text-[11px] font-medium ${
                              active ? "text-violet-300" : done ? "text-zinc-200" : "text-zinc-500"
                            }`}
                          >
                            {step.title}
                          </div>
                          <div className="mt-0.5 hidden text-[10px] text-zinc-500 sm:block">
                            {step.desc}
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {selectedJob.errorMessage && (
                    <div className="mt-4 flex items-start gap-2 rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-200">
                      {selectedJob.status === "cancelled" ? (
                        <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                      ) : (
                        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
                      )}
                      <span>{selectedJob.errorMessage}</span>
                    </div>
                  )}
                </div>
              )}

              {/* HUGE Centered 16:9 Visual-First Object Animation (100% Cloudflare Free) */}
              {selectedJob && visualStory && (
                <div className="mx-auto w-full">
                  <BrowserVideoPlayer
                    key={selectedJob.id}
                    story={visualStory}
                    title={selectedJob.title}
                    width={selectedJob.width || 1280}
                    height={selectedJob.height || 720}
                    fps={selectedJob.fps || 30}
                  />
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-3 px-1 text-xs text-zinc-400">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="font-medium text-zinc-200">{selectedJob.title}</span>
                      <span>·</span>
                      <span>
                        {selectedJob.width}×{selectedJob.height} @ {selectedJob.fps}fps
                      </span>
                      <span>·</span>
                      <span className="text-emerald-400">Rendered in Browser</span>
                    </div>
                  </div>
                </div>
              )}

              {/* HUGE Centered 16:9 Video Output Screen */}
              {activePlayerSrc && (
                <div className="mx-auto w-full">
                  <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#0F172A] shadow-2xl shadow-black/60">
                    <video
                      key={activePlayerSrc}
                      src={activePlayerSrc}
                      controls
                      playsInline
                      autoPlay
                      className="aspect-video w-full bg-[#0F172A] object-contain"
                    />
                  </div>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-3 px-1 text-xs text-zinc-400">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="font-medium text-zinc-200">
                        {selectedSceneId
                          ? scenes.find((s) => s.id === selectedSceneId)?.title ?? "Scene"
                          : selectedJob.title}
                      </span>
                      <span>·</span>
                      <span>
                        {selectedJob.width}×{selectedJob.height} @ {selectedJob.fps}fps
                      </span>
                      {selectedJob.durationSec !== null && !selectedSceneId && (
                        <>
                          <span>·</span>
                          <span>{selectedJob.durationSec.toFixed(1)}s</span>
                        </>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      {scenes.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setVisualPlanOpen((o) => !o)}
                          className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 font-medium transition ${
                            visualPlanOpen
                              ? "border-violet-500/60 bg-violet-500/20 text-violet-100"
                              : "border-white/10 bg-white/[0.04] text-zinc-200 hover:bg-white/[0.09]"
                          }`}
                        >
                          <Layers className="h-3.5 w-3.5 text-violet-400" />
                          Visual plan
                        </button>
                      )}
                      {selectedSceneId && selectedJob.status === "completed" && (
                        <button
                          type="button"
                          onClick={() => setSelectedSceneId(null)}
                          className="rounded-lg border border-violet-500/40 bg-violet-500/15 px-3 py-1.5 font-medium text-violet-200 transition hover:bg-violet-500/25"
                        >
                          Watch Full Video
                        </button>
                      )}
                      {selectedJob.status === "completed" && selectedJob.downloadUrl && (
                        <a
                          href={selectedJob.downloadUrl}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-violet-600 px-3 py-1.5 font-medium text-white transition hover:bg-violet-500"
                        >
                          <Download className="h-3.5 w-3.5" />
                          Download MP4
                        </a>
                      )}
                    </div>
                  </div>

                  {visualPlanOpen && scenes.length > 0 && (
                    <div className="mt-3 rounded-xl border border-white/10 bg-[#14141B]/95 p-3.5 text-xs">
                      <div className="mb-2 flex items-center justify-between text-[11px] font-medium uppercase tracking-wider text-zinc-400">
                        <span>Universal Multi-Subject Plan ({scenes.length} {scenes.length === 1 ? "scene" : "scenes"})</span>
                        <span className="text-emerald-400">Zero AI · Verified · Light Theme</span>
                      </div>
                      <div className="grid gap-1.5 sm:grid-cols-2">
                        {scenes.map((sc) => (
                          <div
                            key={sc.id}
                            className="flex items-center justify-between gap-2 rounded-lg border border-white/[0.06] bg-white/[0.02] px-2.5 py-1.5"
                          >
                            <div className="min-w-0">
                              <div className="truncate font-medium text-zinc-200">
                                {sc.sceneIndex + 1}. {sc.title}
                              </div>
                              <div className="truncate font-mono text-[10px] text-violet-300">
                                {sc.sceneType}
                              </div>
                            </div>
                            <span className="shrink-0 rounded bg-white/[0.06] px-1.5 py-0.5 text-[10px] capitalize text-zinc-400">
                              {sc.status}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Compact Multi-Scene Live Preview Strip */}
              {scenes.length > 1 && (
                <div className="mx-auto w-full">
                  <div className="mb-2 flex items-center justify-between text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                    <span className="inline-flex items-center gap-1.5">
                      <Layers className="h-3.5 w-3.5 text-violet-400" />
                      Scenes ({completedScenesCount}/{scenes.length} ready)
                    </span>
                    <span>Click any ready scene to preview</span>
                  </div>
                  <div className="flex gap-2 overflow-x-auto pb-2">
                    {scenes.map((sc) => {
                      const ready = sc.status === "completed";
                      const active = selectedSceneId === sc.id;
                      return (
                        <button
                          key={sc.id}
                          type="button"
                          disabled={!ready}
                          onClick={() => setSelectedSceneId(sc.id)}
                          className={`flex w-40 shrink-0 flex-col rounded-xl border p-2.5 text-left text-xs transition ${
                            active
                              ? "border-violet-500 bg-violet-500/20 text-white"
                              : ready
                                ? "border-white/10 bg-white/[0.04] text-zinc-200 hover:border-violet-400/50 hover:bg-white/[0.08]"
                                : "cursor-not-allowed border-white/[0.05] bg-white/[0.02] text-zinc-500"
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[10px] text-zinc-400">
                              Scene {sc.sceneIndex + 1}
                            </span>
                            {ready ? (
                              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                            ) : sc.status === "rendering" ? (
                              <Loader2 className="h-3.5 w-3.5 animate-spin text-violet-400" />
                            ) : null}
                          </div>
                          <span className="mt-1 line-clamp-1 font-medium">{sc.title}</span>
                          <span className="mt-0.5 text-[10px] text-zinc-500">
                            {sc.durationSec ? `${sc.durationSec.toFixed(1)}s` : sc.status}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Bottom-Pinned Prompt Bar (never overlaps stage content) */}
        <div className="shrink-0 flex justify-center border-t border-white/[0.06] bg-[#09090B]/95 px-4 pt-3 pb-4 backdrop-blur">
          <div className="relative w-full max-w-3xl">
            {/* Inline Settings Popover */}
            {settingsOpen && (
              <div className="mb-2 grid gap-3 rounded-2xl border border-white/10 bg-[#15151C] p-3.5 shadow-2xl sm:grid-cols-2">
                <div>
                  <div className="mb-1.5 text-[11px] font-medium text-zinc-400">
                    Resolution & FPS
                  </div>
                  <select
                    value={preset}
                    onChange={(e) => setPreset(e.target.value as RenderPresetId)}
                    className="h-9 w-full rounded-lg border border-white/10 bg-[#09090B] px-2.5 text-xs text-white outline-none focus:border-violet-500"
                  >
                    {(Object.keys(RENDER_PRESETS) as RenderPresetId[]).map((key) => (
                      <option key={key} value={key}>
                        {RENDER_PRESETS[key].label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <div className="mb-1.5 text-[11px] font-medium text-zinc-400">Category</div>
                  <div className="grid grid-cols-3 rounded-lg border border-white/10 bg-[#09090B] p-1 text-xs">
                    {(["auto", "general", "educational"] as const).map((cat) => (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => setCategory(cat)}
                        className={`rounded-md py-1 capitalize transition ${
                          category === cat
                            ? "bg-violet-600 font-medium text-white"
                            : "text-zinc-400 hover:text-white"
                        }`}
                      >
                        {cat}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            <div className="flex items-end gap-2 rounded-2xl border border-white/[0.12] bg-[#14141A]/95 px-3 py-2 shadow-2xl shadow-black/60 backdrop-blur">
              <button
                type="button"
                onClick={() => setSettingsOpen((o) => !o)}
                title="Video quality & category settings"
                className="mb-0.5 flex shrink-0 items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-2.5 py-2 text-[11px] text-zinc-300 transition hover:bg-white/[0.09] hover:text-white"
              >
                <SlidersHorizontal className="h-3.5 w-3.5 text-violet-400" />
                <span className="hidden sm:inline">{preset}</span>
              </button>

              <textarea
                ref={inputRef}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey && detectedScenes === 1 && prompt.length < 200) {
                    e.preventDefault();
                    handleGenerate();
                  } else if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                    e.preventDefault();
                    handleGenerate();
                  }
                }}
                rows={detectedScenes > 1 ? 3 : 1}
                maxLength={30000}
                placeholder={
                  isSelectedActive
                    ? "Click the cancel button to stop generation..."
                    : "Describe any animation or paste a # SCENE 1: ... script..."
                }
                className="max-h-40 min-h-[36px] flex-1 resize-none bg-transparent py-2 text-sm text-white placeholder:text-zinc-500 focus:outline-none"
              />

              {detectedScenes > 1 && (
                <span className="mb-2 hidden shrink-0 rounded-full border border-violet-500/40 bg-violet-500/20 px-2 py-0.5 font-mono text-[10px] text-violet-200 sm:inline">
                  {detectedScenes} scenes
                </span>
              )}

              {isSelectedActive && selectedJob ? (
                <button
                  type="button"
                  onClick={() => cancelMutation.mutate({ id: selectedJob.id })}
                  disabled={cancelMutation.isPending}
                  title="Stop generation"
                  className="mb-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-amber-500/20 text-amber-300 ring-1 ring-amber-500/40 transition hover:bg-amber-500/30"
                >
                  <X className="h-4 w-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => handleGenerate()}
                  disabled={createMutation.isPending || !prompt.trim()}
                  title="Generate MP4 video"
                  className="mb-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-white transition hover:bg-violet-500 disabled:opacity-40"
                >
                  {createMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <ArrowUp className="h-4 w-4" />
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
