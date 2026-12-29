import { Link, createFileRoute } from "@tanstack/react-router";
import { BookOpen, PlayCircle } from "lucide-react";

import { useI18n } from "@/i18n/use-i18n";

export const Route = createFileRoute("/_auth/learning")({
  component: LearningPage,
});

const EXAMPLE_PROMPTS = [
  {
    category: "Mathematics",
    en: "Explain 2 + 2 using two groups of apples. Show two apples, introduce two more, combine them, count all four and explain the answer.",
    te: "రెండు ఆపిల్స్ సమూహాలతో 2 + 2 ను వివరించండి.",
  },
  {
    category: "Algebra",
    en: "Explain (a+b)² using a visual square-area demonstration. Show the component areas and derive a² + 2ab + b².",
    te: "(a+b)² చతురస్ర వైశాల్య నిరూపణను వివరించండి.",
  },
  {
    category: "Physics",
    en: "Show a car moving toward a ball. Explain position, velocity, acceleration and collision using appropriate visual movement.",
    te: "కారు బంతి వైపు కదులుతూ ఢీకొనే దృశ్యాన్ని వేగం, త్వరణంతో చూపండి.",
  },
  {
    category: "Gravity",
    en: "Explain gravity by showing an object falling toward Earth. Demonstrate the direction of gravitational force.",
    te: "భూమి వైపు వస్తువు పడటం ద్వారా గురుత్వాకర్షణను వివరించండి.",
  },
  {
    category: "Chemistry",
    en: "Explain how water molecules are formed, showing hydrogen and oxygen atoms and the bonds between them.",
    te: "హైడ్రోజన్, ఆక్సిజన్ పరమాణువుల బంధంతో నీటి అణువు ఏర్పడే విధానాన్ని వివరించండి.",
  },
  {
    category: "Biology",
    en: "Explain photosynthesis using a plant, sunlight, water entering the roots, carbon dioxide and oxygen release.",
    te: "మొక్క, సూర్యకాంతి, వేర్ల ద్వారా నీరు, కార్బన్ డయాక్సైడ్ మరియు ఆక్సిజన్ విడుదలతో కిరణజన్య సంయోగక్రియను వివరించండి.",
  },
  {
    category: "Graphs",
    en: "Compare the number of boys and girls using a clear animated bar chart with labels and values.",
    te: "అబ్బాయిలు మరియు అమ్మాయిల సంఖ్యను బార్ చార్ట్ ద్వారా పోల్చండి.",
  },
  {
    category: "Temperature",
    en: "Explain temperature using a thermometer and show how the reading changes when an object heats up and cools down.",
    te: "థర్మామీటర్ ఉపయోగించి ఉష్ణోగ్రత పెరుగుదల మరియు తగ్గుదలను చూపండి.",
  },
  {
    category: "Storytelling",
    en: "Create a short animated story about a child planting a tree, watering it and watching it grow.",
    te: "ఒక చిన్నపిల్ల చెట్టు నాటి, నీరు పోసి, అది పెరగడాన్ని చూసే చిన్న కథను రూపొందించండి.",
  },
];

function LearningPage() {
  const { lang } = useI18n();

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 text-slate-100">
      <div className="flex items-center gap-3">
        <BookOpen className="h-7 w-7 text-cyan-400" />
        <div>
          <h1 className="text-2xl font-bold">
            {lang === "te" ? "ఆఫ్‌లైన్ అభ్యాస కేంద్రం" : "Offline Learning Center"}
          </h1>
          <p className="text-sm text-slate-400">
            {lang === "te"
              ? "ఇంగ్లీష్ & తెలుగు మార్గదర్శినులు, Scene DSL v2.0 డాక్యుమెంటేషన్ మరియు 9 నమూనా ప్రాంప్ట్‌లు."
              : "English & Telugu user manuals, Scene DSL v2.0 reference, Manim guide, troubleshooting & 9 built-in examples."}
          </p>
        </div>
      </div>

      <section className="mt-6 grid gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <h2 className="font-semibold text-white">1. Beginner Walkthrough</h2>
          <p className="mt-1 text-xs text-slate-400">
            Enter a prompt in English or Telugu in Universal Workspace → inspect automatically chosen objects → preview storyboard → export 1080p30 MP4/H.264.
          </p>
        </div>
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <h2 className="font-semibold text-white">2. Scene DSL v2.0 & Manim</h2>
          <p className="mt-1 text-xs text-slate-400">
            Every scene stores language-independent objects, transforms, keyframes, camera tracks, physics fidelity flags, audio cues, and subtitles. Inspect generated Python in Advanced Mode.
          </p>
        </div>
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
          <h2 className="font-semibold text-white">3. Strict Zero-AI Architecture</h2>
          <p className="mt-1 text-xs text-slate-400">
            All NLP, object selection, physics, SymPy validation, narration, offline SAPI5/eSpeak-NG TTS, and rendering run deterministically without any AI models or APIs.
          </p>
        </div>
      </section>

      <h2 className="mt-8 text-lg font-semibold text-white">
        {lang === "te" ? "9 ఆమోద పరీక్ష ఉదాహరణలు" : "9 Acceptance Test Example Prompts"}
      </h2>
      <div className="mt-4 grid gap-3 md:grid-cols-3">
        {EXAMPLE_PROMPTS.map((ex) => (
          <div key={ex.category} className="flex flex-col justify-between rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div>
              <span className="rounded bg-blue-500/15 px-2 py-0.5 text-[10px] font-medium uppercase text-blue-300">
                {ex.category}
              </span>
              <p className="mt-2 text-xs text-slate-200">{lang === "te" ? ex.te : ex.en}</p>
            </div>
            <Link
              to="/workspace"
              className="mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:underline"
            >
              <PlayCircle className="h-3.5 w-3.5" /> Open in Workspace
            </Link>
          </div>
        ))}
      </div>
    </main>
  );
}
