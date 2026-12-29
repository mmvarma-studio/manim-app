export type SupportedLanguage = "en" | "te" | "hi";

export type VisualStyleId =
  | "math_viz"
  | "physics_viz"
  | "chemistry_viz"
  | "biology_viz"
  | "educational_cartoon"
  | "stickman"
  | "storytelling"
  | "scientific_illustration"
  | "minimalist_diagram"
  | "professional_presentation";

export type EnvironmentId =
  | "classroom"
  | "laboratory"
  | "road"
  | "city"
  | "mountains"
  | "space"
  | "forest"
  | "home"
  | "outdoor"
  | "clean_math"
  | "night_sky"
  | "custom";

export type SubjectDomain =
  | "mathematics"
  | "algebra"
  | "geometry"
  | "statistics"
  | "physics"
  | "chemistry"
  | "biology"
  | "geography"
  | "weather"
  | "history"
  | "astronomy"
  | "computer_science"
  | "storytelling"
  | "everyday"
  | "general_science";

export type KnowledgeManifest = {
  schemaVersion: string;
  contentVersion: string;
  description: string;
  policy: "strict_no_ai";
  supportedLanguages: SupportedLanguage[];
  packs: Record<string, string>;
};

export type LanguageDictionary = {
  language: SupportedLanguage;
  nativeName: string;
  direction: "ltr" | "rtl";
  scriptRanges: Array<[number, number]>;
  numberWords: Record<string, number>;
  stopWords: string[];
  actionVerbs: Record<string, string[]>;
  relationPhrases: Record<string, string[]>;
  subjectKeywords: Record<string, string[]>;
  styleHints: Record<string, VisualStyleId>;
  environmentHints: Record<string, EnvironmentId>;
  questionWords: string[];
  unitAliases: Record<string, string>;
  colorWords: Record<string, string>;
  narrationTemplates: Record<string, string>;
};

export type ObjectCatalogEntry = {
  id: string;
  category:
    | "fruits"
    | "food"
    | "vehicles"
    | "characters"
    | "animals"
    | "plants"
    | "everyday"
    | "geometry"
    | "buildings"
    | "science"
    | "astronomy"
    | "laboratory"
    | "classroom"
    | "diagrams";
  labelEn: string;
  labelTe: string;
  svgFile: string | null;
  manimBuilder: string | null;
  defaultSize: number;
  defaultColor: string;
  anchor: "center" | "bottom";
  tags: string[];
  compatibleActions: string[];
  fallbackShape: "circle" | "rounded_rect" | "triangle" | "capsule" | "hexagon" | "icon_badge";
};

export type EnvironmentDefinition = {
  id: EnvironmentId;
  labelEn: string;
  labelTe: string;
  skyTop: string;
  skyBottom: string;
  groundColor: string;
  groundY: number;
  accentColor: string;
  textColor: string;
  isDark: boolean;
  layers: Array<{
    kind: "gradient" | "grid" | "horizon" | "road" | "clouds" | "stars" | "trees" | "buildings" | "mountains" | "soil" | "lab_bench" | "chalkboard" | "room_wall";
    depth: number;
    color: string;
    opacity: number;
  }>;
  ambientMotions: string[];
  recommendedSubjects: SubjectDomain[];
};

export type ConceptDefinition = {
  id: string;
  subject: SubjectDomain;
  labelEn: string;
  labelTe: string;
  summaryEn: string;
  summaryTe: string;
  recommendedStyle: VisualStyleId;
  recommendedEnvironment: EnvironmentId;
  preferredEngine: "manim" | "svg" | "html_css_js" | "auto";
  defaultObjects: string[];
  formula?: string;
  equationBalanced?: boolean;
  scientificFidelity: "exact" | "simplified" | "illustrative";
  approximationNoteEn?: string;
  approximationNoteTe?: string;
  keywordsEn: string[];
  keywordsTe: string[];
  sceneSequence: Array<{
    role: "introduction" | "setup" | "explanation" | "demonstration" | "step_by_step" | "result" | "summary";
    titleEn: string;
    titleTe: string;
    minDurationSec: number;
  }>;
};

export type ActionDefinition = {
  id: string;
  labelEn: string;
  category: "lifecycle" | "transform" | "motion" | "interaction" | "math" | "camera" | "narration";
  defaultDurationSec: number;
  supportsPhysics: boolean;
  params: string[];
  descriptionEn: string;
};

export type ScienceMathRules = {
  version: string;
  constants: Record<string, { value: number; unit: string; symbol: string; note: string }>;
  units: Record<string, { dimension: string; toSiFactor: number; toSiOffset?: number; siUnit: string }>;
  elements: Record<string, { symbol: string; name: string; atomicNumber: number; atomicMass: number; valency: number; color: string; radius: number }>;
  molecules: Record<string, { formula: string; name: string; atoms: Record<string, number>; bondAngleDeg?: number; geometry: string; simplified: boolean }>;
  reactions: Record<string, { equation: string; reactants: Record<string, number>; products: Record<string, number>; note: string }>;
};

export type SceneTemplateDefinition = {
  id: string;
  role: "introduction" | "setup" | "explanation" | "demonstration" | "step_by_step" | "result" | "summary";
  labelEn: string;
  labelTe: string;
  defaultDurationSec: number;
  defaultTransition: "cut" | "fade" | "dissolve" | "slide_left" | "zoom";
  layout: "center" | "split_lr" | "grid" | "timeline_row" | "full_stage" | "chart" | "equation_focus";
};
