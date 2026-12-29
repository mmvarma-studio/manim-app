import { z } from "zod";

import { HexColorSchema, SafeIdSchema, Vec3Schema } from "./schema";

export const SCENE_DSL_V2_VERSION = "2.0" as const;

export const DSL_V2_LIMITS = {
  MAX_SCENES: 40,
  MAX_OBJECTS_PER_SCENE: 120,
  MAX_ACTIONS_PER_SCENE: 200,
  MAX_KEYFRAMES_PER_TRACK: 120,
  MAX_TOTAL_DURATION_SEC: 900,
  MAX_PROMPT_LENGTH: 4000,
  MIN_DURATION_SEC: 0.1,
  MAX_SCENE_DURATION_SEC: 120,
} as const;

export const DEFAULT_EXPORT_PROFILE = {
  format: "mp4" as const,
  codec: "h264" as const,
  width: 1920,
  height: 1080,
  fps: 30,
  aspect: "landscape" as const,
  bitrateKbps: 6000,
  quality: "high" as const,
  includeAudio: true,
  burnSubtitles: false,
} as const;

export const LanguageSchema = z.enum(["en", "te", "hi"]);
export type LanguageCode = z.infer<typeof LanguageSchema>;

export const VisualStyleSchema = z.enum([
  "math_viz",
  "physics_viz",
  "chemistry_viz",
  "biology_viz",
  "educational_cartoon",
  "stickman",
  "storytelling",
  "scientific_illustration",
  "minimalist_diagram",
  "professional_presentation",
]);
export type VisualStyle = z.infer<typeof VisualStyleSchema>;

export const EnvironmentIdSchema = z.enum([
  "classroom",
  "laboratory",
  "road",
  "city",
  "mountains",
  "space",
  "forest",
  "home",
  "outdoor",
  "clean_math",
  "night_sky",
  "custom",
]);
export type EnvironmentIdV2 = z.infer<typeof EnvironmentIdSchema>;

export const RenderEngineSchema = z.enum(["auto", "manim", "svg", "html_css_js"]);
export type RenderEngineId = z.infer<typeof RenderEngineSchema>;

export const SceneRoleSchema = z.enum([
  "introduction",
  "setup",
  "explanation",
  "demonstration",
  "step_by_step",
  "result",
  "summary",
]);
export type SceneRole = z.infer<typeof SceneRoleSchema>;

export const TransitionTypeSchema = z.enum(["cut", "fade", "dissolve", "slide_left", "zoom"]);
export type TransitionType = z.infer<typeof TransitionTypeSchema>;

export const EasingSchema = z.enum([
  "linear",
  "ease_in",
  "ease_out",
  "ease_in_out",
  "smooth",
  "spring",
  "bounce",
]);
export type EasingType = z.infer<typeof EasingSchema>;

export const ScientificFidelitySchema = z.enum(["exact", "simplified", "illustrative"]);
export type ScientificFidelity = z.infer<typeof ScientificFidelitySchema>;

export const CharacterExpressionSchema = z.enum([
  "neutral",
  "happy",
  "curious",
  "surprised",
  "thinking",
  "sad",
  "speaking",
]);
export type CharacterExpression = z.infer<typeof CharacterExpressionSchema>;

export const StickmanRigSchema = z.object({
  headRadius: z.number().min(0.1).max(0.8).default(0.28),
  torsoLength: z.number().min(0.2).max(1.5).default(0.65),
  armLength: z.number().min(0.2).max(1.2).default(0.5),
  legLength: z.number().min(0.2).max(1.4).default(0.62),
  strokeWidth: z.number().min(1).max(12).default(4),
  skinColor: HexColorSchema.default("#FDE68A"),
  shirtColor: HexColorSchema.default("#2563EB"),
  pantsColor: HexColorSchema.default("#1E293B"),
  expression: CharacterExpressionSchema.default("happy"),
  pose: z
    .object({
      leftShoulderDeg: z.number().min(-180).max(180).default(-35),
      rightShoulderDeg: z.number().min(-180).max(180).default(35),
      leftElbowDeg: z.number().min(-180).max(180).default(-15),
      rightElbowDeg: z.number().min(-180).max(180).default(15),
      leftHipDeg: z.number().min(-180).max(180).default(-18),
      rightHipDeg: z.number().min(-180).max(180).default(18),
      leftKneeDeg: z.number().min(-180).max(180).default(5),
      rightKneeDeg: z.number().min(-180).max(180).default(-5),
      torsoTiltDeg: z.number().min(-60).max(60).default(0),
    })
    .default({
      leftShoulderDeg: -35,
      rightShoulderDeg: 35,
      leftElbowDeg: -15,
      rightElbowDeg: 15,
      leftHipDeg: -18,
      rightHipDeg: 18,
      leftKneeDeg: 5,
      rightKneeDeg: -5,
      torsoTiltDeg: 0,
    }),
});
export type StickmanRig = z.infer<typeof StickmanRigSchema>;

export const PhysicsBodySchema = z.object({
  enabled: z.boolean().default(false),
  massKg: z.number().positive().max(100000).default(1),
  velocity: z.tuple([z.number().finite(), z.number().finite()]).default([0, 0]),
  acceleration: z.tuple([z.number().finite(), z.number().finite()]).default([0, 0]),
  frictionCoeff: z.number().min(0).max(2).default(0),
  restitution: z.number().min(0).max(1).default(0.6),
  gravityScale: z.number().min(-5).max(5).default(0),
  fidelity: ScientificFidelitySchema.default("simplified"),
});
export type PhysicsBody = z.infer<typeof PhysicsBodySchema>;

export const TransformSchema = z.object({
  position: Vec3Schema.default([0, 0, 0]),
  rotationDeg: z.number().finite().min(-3600).max(3600).default(0),
  scale: z.number().finite().min(0.05).max(12).default(1),
  opacity: z.number().finite().min(0).max(1).default(1),
  zIndex: z.number().int().min(-100).max(1000).default(10),
});
export type Transform = z.infer<typeof TransformSchema>;

export const DslKeyframeSchema = z.object({
  timeSec: z.number().min(0).max(DSL_V2_LIMITS.MAX_SCENE_DURATION_SEC),
  position: Vec3Schema.optional(),
  rotationDeg: z.number().finite().optional(),
  scale: z.number().finite().min(0.01).max(20).optional(),
  opacity: z.number().finite().min(0).max(1).optional(),
  easing: EasingSchema.default("smooth"),
});
export type DslKeyframe = z.infer<typeof DslKeyframeSchema>;

export const ObjectProvenanceSchema = z.object({
  source: z.enum(["explicit", "synonym", "concept_default", "fallback", "manual"]).default("explicit"),
  score: z.number().finite().default(0),
  reasons: z.array(z.string()).default([]),
});

export const DslObjectV2Schema = z.object({
  id: SafeIdSchema,
  assetId: z.string().min(1).max(80),
  category: z.string().min(1).max(40).default("everyday"),
  label: z.string().max(240).default(""),
  groupId: z.string().max(64).optional(),
  continuityKey: z.string().max(64).optional(),
  color: HexColorSchema.default("#3B82F6"),
  fillOpacity: z.number().min(0).max(1).default(0.85),
  strokeColor: HexColorSchema.optional(),
  strokeWidth: z.number().min(0).max(20).default(2),
  text: z.string().max(600).optional(),
  latex: z.string().max(600).optional(),
  fontFamily: z.string().max(120).optional(),
  fontSize: z.number().min(8).max(180).optional(),
  rig: StickmanRigSchema.optional(),
  physics: PhysicsBodySchema.optional(),
  transform: TransformSchema.default({
    position: [0, 0, 0],
    rotationDeg: 0,
    scale: 1,
    opacity: 1,
    zIndex: 10,
  }),
  keyframes: z.array(DslKeyframeSchema).max(DSL_V2_LIMITS.MAX_KEYFRAMES_PER_TRACK).default([]),
  visibleFromSec: z.number().min(0).default(0),
  visibleUntilSec: z.number().min(0).optional(),
  provenance: ObjectProvenanceSchema.optional(),
  metadata: z.record(z.string(), z.unknown()).default({}),
});
export type DslObjectV2 = z.infer<typeof DslObjectV2Schema>;

export const DslActionV2Schema = z.object({
  id: SafeIdSchema,
  type: z.string().min(1).max(64),
  targetId: z.string().max(64).optional(),
  targetIds: z.array(SafeIdSchema).default([]),
  targetObjectId: SafeIdSchema.optional(),
  startSec: z.number().min(0).default(0),
  durationSec: z.number().min(0.1).max(60).default(1.0),
  easing: EasingSchema.default("smooth"),
  params: z.record(z.string(), z.unknown()).default({}),
});
export type DslActionV2 = z.infer<typeof DslActionV2Schema>;

export const CameraKeyframeSchema = z.object({
  timeSec: z.number().min(0),
  x: z.number().finite().min(-20).max(20).default(0),
  y: z.number().finite().min(-12).max(12).default(0),
  zoom: z.number().finite().min(0.25).max(5).default(1),
  rotationDeg: z.number().finite().min(-180).max(180).default(0),
  depthParallax: z.number().finite().min(0).max(1).default(0.25),
  followTargetId: SafeIdSchema.optional(),
  easing: EasingSchema.default("smooth"),
});
export type CameraKeyframe = z.infer<typeof CameraKeyframeSchema>;

export const SubtitleCueSchema = z.object({
  id: z.string().min(1).max(64),
  startSec: z.number().min(0),
  endSec: z.number().min(0),
  text: z.string().max(400),
  language: LanguageSchema.default("en"),
  speaker: z.string().max(64).optional(),
});
export type SubtitleCue = z.infer<typeof SubtitleCueSchema>;

export const AudioCueSchema = z.object({
  id: z.string().min(1).max(64),
  kind: z.enum(["narration", "dialogue", "sfx", "bgm", "imported"]),
  assetId: z.string().max(160),
  startSec: z.number().min(0).default(0),
  durationSec: z.number().min(0).optional(),
  trimStartSec: z.number().min(0).default(0),
  trimEndSec: z.number().min(0).optional(),
  volume: z.number().min(0).max(2).default(1),
  fadeInSec: z.number().min(0).max(10).default(0),
  fadeOutSec: z.number().min(0).max(10).default(0),
  loop: z.boolean().default(false),
  text: z.string().max(800).optional(),
});
export type AudioCue = z.infer<typeof AudioCueSchema>;

export const TimelineMarkerSchema = z.object({
  id: z.string().min(1).max(64),
  timeSec: z.number().min(0),
  label: z.string().max(120),
  color: HexColorSchema.default("#F59E0B"),
});

export const ValidationCheckSchema = z.object({
  id: z.string(),
  passed: z.boolean(),
  fidelity: ScientificFidelitySchema.default("exact"),
  message: z.string(),
});
export type ValidationCheck = z.infer<typeof ValidationCheckSchema>;

export const SceneV2Schema = z.object({
  id: SafeIdSchema,
  role: SceneRoleSchema.default("demonstration"),
  title: z.string().min(1).max(160),
  description: z.string().max(600).default(""),
  engine: RenderEngineSchema.default("auto"),
  templateKind: z.string().max(80).default("generic_visual"),
  environment: EnvironmentIdSchema.default("clean_math"),
  customBackgroundAssetId: z.string().max(120).optional(),
  durationSec: z.number().min(0.5).max(DSL_V2_LIMITS.MAX_SCENE_DURATION_SEC).default(3.5),
  transitionOut: TransitionTypeSchema.default("fade"),
  transitionDurationSec: z.number().min(0).max(2.5).default(0.45),
  objects: z.array(DslObjectV2Schema).max(DSL_V2_LIMITS.MAX_OBJECTS_PER_SCENE).default([]),
  actions: z.array(DslActionV2Schema).max(DSL_V2_LIMITS.MAX_ACTIONS_PER_SCENE).default([]),
  camera: z.object({
    mode: z.enum(["auto", "manual", "follow"]).default("auto"),
    keyframes: z.array(CameraKeyframeSchema).default([]),
  }).default({ mode: "auto", keyframes: [] }),
  narration: z.string().max(1200).default(""),
  dialogue: z.array(z.object({
    speakerId: z.string().max(64),
    text: z.string().max(400),
    startSec: z.number().min(0),
    durationSec: z.number().min(0.2),
  })).default([]),
  subtitles: z.array(SubtitleCueSchema).default([]),
  audioCues: z.array(AudioCueSchema).default([]),
  markers: z.array(TimelineMarkerSchema).default([]),
  mathData: z.record(z.string(), z.unknown()).default({}),
  chartData: z.record(z.string(), z.unknown()).optional(),
});
export type SceneV2 = z.infer<typeof SceneV2Schema>;

export const ExportProfileSchema = z.object({
  format: z.enum(["mp4", "webm", "gif"]).default("mp4"),
  codec: z.enum(["h264", "vp9", "gif"]).default("h264"),
  width: z.number().int().min(320).max(3840).default(1920),
  height: z.number().int().min(240).max(2160).default(1080),
  fps: z.number().int().min(10).max(60).default(30),
  aspect: z.enum(["landscape", "portrait", "square", "custom"]).default("landscape"),
  bitrateKbps: z.number().int().min(500).max(30000).default(6000),
  quality: z.enum(["draft", "medium", "high", "ultra"]).default("high"),
  includeAudio: z.boolean().default(true),
  burnSubtitles: z.boolean().default(false),
});
export type ExportProfile = z.infer<typeof ExportProfileSchema>;

export const SceneDslV2Schema = z.object({
  dslVersion: z.literal(SCENE_DSL_V2_VERSION).default(SCENE_DSL_V2_VERSION),
  projectId: z.string().max(80).optional(),
  title: z.string().min(1).max(200),
  prompt: z.string().max(DSL_V2_LIMITS.MAX_PROMPT_LENGTH).default(""),
  language: LanguageSchema.default("en"),
  subject: z.string().max(64).default("general_science"),
  conceptId: z.string().max(80).optional(),
  style: VisualStyleSchema.default("educational_cartoon"),
  defaultEnvironment: EnvironmentIdSchema.default("clean_math"),
  exportProfile: ExportProfileSchema.default({ ...DEFAULT_EXPORT_PROFILE }),
  scenes: z.array(SceneV2Schema).min(1).max(DSL_V2_LIMITS.MAX_SCENES),
  relationships: z.array(z.object({
    source: z.string(),
    relation: z.string(),
    target: z.string(),
    description: z.string(),
  })).default([]),
  validation: z.object({
    ok: z.boolean().default(true),
    fidelity: ScientificFidelitySchema.default("exact"),
    checks: z.array(ValidationCheckSchema).default([]),
    warnings: z.array(z.string()).default([]),
    approximations: z.array(z.string()).default([]),
    unsupportedParts: z.array(z.string()).default([]),
  }).default({
    ok: true,
    fidelity: "exact",
    checks: [],
    warnings: [],
    approximations: [],
    unsupportedParts: [],
  }),
  knowledgeVersion: z.string().default("1.0.0"),
  policy: z.literal("strict_no_ai").default("strict_no_ai"),
});
export type SceneDslV2 = z.infer<typeof SceneDslV2Schema>;

export function totalDslDurationSec(dsl: SceneDslV2): number {
  return Number(dsl.scenes.reduce((acc, s) => acc + s.durationSec, 0).toFixed(2));
}

export function exportSceneDslV2JsonSchema(): Record<string, unknown> {
  return z.toJSONSchema(SceneDslV2Schema) as Record<string, unknown>;
}
