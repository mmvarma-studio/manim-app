import { z } from "zod";

export const SCENE_IR_VERSION = "1.0" as const;

export const SCENE_LIMITS = {
  MAX_SCENES: 5,
  MAX_OBJECTS_PER_SCENE: 25,
  MAX_ACTIONS_PER_SCENE: 40,
  MAX_TOTAL_DURATION_SEC: 60,
  MAX_PROMPT_LENGTH: 1200,
  MIN_DURATION_SEC: 0.1,
  MAX_ACTION_DURATION_SEC: 10,
  MIN_COORD_X: -6.5,
  MAX_COORD_X: 6.5,
  MIN_COORD_Y: -3.5,
  MAX_COORD_Y: 3.5,
} as const;

export const JOB_STATUSES = [
  "queued",
  "parsing",
  "planning",
  "rendering",
  "encoding",
  "completed",
  "failed",
  "cancelled",
] as const;
export const JobStatusSchema = z.enum(JOB_STATUSES);
export type JobStatus = z.infer<typeof JobStatusSchema>;

export const CATEGORIES = ["general", "educational"] as const;
export const CategorySchema = z.enum(CATEGORIES);
export type Category = z.infer<typeof CategorySchema>;

export const RENDER_PRESETS = {
  "480p15": { width: 854, height: 480, fps: 15, label: "480p · 15 fps (Draft)" },
  "720p30": { width: 1280, height: 720, fps: 30, label: "720p · 30 fps (HD)" },
  "1080p30": { width: 1920, height: 1080, fps: 30, label: "1080p · 30 fps (Full HD)" },
} as const;

export const RenderPresetIdSchema = z.enum(["480p15", "720p30", "1080p30"]);
export type RenderPresetId = z.infer<typeof RenderPresetIdSchema>;

export const RenderSettingsSchema = z.object({
  preset: RenderPresetIdSchema.default("480p15"),
  width: z.number().int().min(320).max(1920).default(854),
  height: z.number().int().min(240).max(1080).default(480),
  fps: z.number().int().min(10).max(30).default(15),
});
export type RenderSettings = z.infer<typeof RenderSettingsSchema>;

export const HexColorSchema = z
  .string()
  .regex(/^#[0-9A-Fa-f]{6}$/, "Color must be a 6-digit hex code like #3B82F6");

export const SafeIdSchema = z
  .string()
  .regex(/^[a-zA-Z0-9_-]{1,64}$/, "ID must be 1-64 alphanumeric, dash, or underscore characters");

export const Vec3Schema = z.tuple([
  z.number().finite().min(-10).max(10),
  z.number().finite().min(-6).max(6),
  z.number().finite().min(-5).max(5),
]);
export type Vec3 = z.infer<typeof Vec3Schema>;

export const OBJECT_TYPES = [
  "circle",
  "square",
  "rectangle",
  "triangle",
  "line",
  "arrow",
  "dot",
  "text",
  "equation",
  "graph",
  "stickman",
] as const;
export const ObjectTypeSchema = z.enum(OBJECT_TYPES);
export type ObjectType = z.infer<typeof ObjectTypeSchema>;

export const ACTION_TYPES = [
  "create",
  "draw",
  "show",
  "hide",
  "move",
  "rotate",
  "scale",
  "transform",
  "fade",
  "bounce",
  "label_sides",
  "highlight",
  "wait",
] as const;
export const ActionTypeSchema = z.enum(ACTION_TYPES);
export type ActionType = z.infer<typeof ActionTypeSchema>;

export const DIRECTIONS = [
  "left",
  "right",
  "up",
  "down",
  "center",
  "forward",
  "backward",
] as const;
export const DirectionSchema = z.enum(DIRECTIONS);
export type Direction = z.infer<typeof DirectionSchema>;

export const EDUCATIONAL_TEMPLATE_IDS = [
  "custom",
  "arithmetic_equation",
  "triangle_side_labels",
  "pythagorean_theorem",
] as const;
export const EducationalTemplateIdSchema = z.enum(EDUCATIONAL_TEMPLATE_IDS);
export type EducationalTemplateId = z.infer<typeof EducationalTemplateIdSchema>;

const baseObjectFields = {
  id: SafeIdSchema,
  color: HexColorSchema.default("#3B82F6"),
  fillOpacity: z.number().finite().min(0).max(1).default(0.25),
  strokeWidth: z.number().finite().min(0.5).max(12).default(4),
  scale: z.number().finite().min(0.1).max(5).default(1),
  position: Vec3Schema.default([0, 0, 0]),
  label: z.string().max(80).optional(),
};

export const CircleObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("circle"),
  radius: z.number().finite().min(0.1).max(3.5).default(1.2),
});

export const SquareObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("square"),
  sideLength: z.number().finite().min(0.2).max(5).default(2.0),
});

export const RectangleObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("rectangle"),
  width: z.number().finite().min(0.2).max(8).default(2.8),
  height: z.number().finite().min(0.2).max(5).default(1.6),
});

export const TriangleObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("triangle"),
  sideLength: z.number().finite().min(0.4).max(5).default(2.6),
  rightTriangle: z.boolean().default(false),
  legA: z.number().finite().min(0.5).max(5).default(2.4),
  legB: z.number().finite().min(0.5).max(6).default(3.2),
  sideLabels: z.tuple([z.string().max(24), z.string().max(24), z.string().max(24)]).optional(),
  showRightAngle: z.boolean().default(false),
});

export const LineObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("line"),
  endPosition: Vec3Schema.default([2, 0, 0]),
});

export const ArrowObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("arrow"),
  endPosition: Vec3Schema.default([2, 0, 0]),
});

export const DotObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("dot"),
  radius: z.number().finite().min(0.04).max(0.6).default(0.12),
});

export const TextObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("text"),
  text: z.string().min(1).max(160),
  fontSize: z.number().finite().min(14).max(96).default(36),
  color: HexColorSchema.default("#F8FAFC"),
  fillOpacity: z.number().finite().min(0).max(1).default(1),
});

export const EquationObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("equation"),
  latex: z.string().min(1).max(160),
  fallbackText: z.string().min(1).max(160),
  fontSize: z.number().finite().min(18).max(108).default(56),
  color: HexColorSchema.default("#F8FAFC"),
  fillOpacity: z.number().finite().min(0).max(1).default(1),
});

export const GraphObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("graph"),
  expression: z.string().min(1).max(80).default("x"),
  xRange: z.tuple([z.number().finite().min(-10).max(10), z.number().finite().min(-10).max(10)]).default([-4, 4]),
  yRange: z.tuple([z.number().finite().min(-10).max(10), z.number().finite().min(-10).max(10)]).default([-3, 3]),
});

export const StickmanObjectSchema = z.object({
  ...baseObjectFields,
  type: z.literal("stickman"),
  height: z.number().finite().min(0.6).max(4).default(2.0),
  color: HexColorSchema.default("#F8FAFC"),
  fillOpacity: z.number().finite().min(0).max(1).default(0),
});

export const SceneObjectSchema = z.discriminatedUnion("type", [
  CircleObjectSchema,
  SquareObjectSchema,
  RectangleObjectSchema,
  TriangleObjectSchema,
  LineObjectSchema,
  ArrowObjectSchema,
  DotObjectSchema,
  TextObjectSchema,
  EquationObjectSchema,
  GraphObjectSchema,
  StickmanObjectSchema,
]);
export type SceneObject = z.infer<typeof SceneObjectSchema>;

export const SceneActionSchema = z.object({
  id: SafeIdSchema,
  type: ActionTypeSchema,
  targetId: SafeIdSchema,
  duration: z.number().finite().min(SCENE_LIMITS.MIN_DURATION_SEC).max(SCENE_LIMITS.MAX_ACTION_DURATION_SEC).default(1.0),
  delay: z.number().finite().min(0).max(5).default(0),
  direction: DirectionSchema.optional(),
  distance: z.number().finite().min(0.1).max(6).optional(),
  angleDeg: z.number().finite().min(-720).max(720).optional(),
  factor: z.number().finite().min(0.1).max(5).optional(),
  targetObjectId: SafeIdSchema.optional(),
  text: z.string().max(120).optional(),
  color: HexColorSchema.optional(),
  sideLabels: z.tuple([z.string().max(24), z.string().max(24), z.string().max(24)]).optional(),
});
export type SceneAction = z.infer<typeof SceneActionSchema>;

export const ParseWarningSchema = z.object({
  code: z.string().max(64),
  message: z.string().max(240),
  segment: z.string().max(160).optional(),
});
export type ParseWarning = z.infer<typeof ParseWarningSchema>;

export const SceneSpecSchema = z.object({
  id: SafeIdSchema,
  title: z.string().min(1).max(100),
  templateId: EducationalTemplateIdSchema.default("custom"),
  objects: z.array(SceneObjectSchema).max(SCENE_LIMITS.MAX_OBJECTS_PER_SCENE),
  actions: z.array(SceneActionSchema).max(SCENE_LIMITS.MAX_ACTIONS_PER_SCENE),
  caption: z.string().max(160).optional(),
  holdDuration: z.number().finite().min(0.2).max(5).default(1.0),
});
export type SceneSpec = z.infer<typeof SceneSpecSchema>;

export const SceneIRSchema = z.object({
  version: z.literal(SCENE_IR_VERSION),
  category: CategorySchema,
  prompt: z.string().min(1).max(SCENE_LIMITS.MAX_PROMPT_LENGTH),
  title: z.string().min(1).max(120),
  backgroundColor: HexColorSchema.default("#0F172A"),
  settings: RenderSettingsSchema,
  scenes: z.array(SceneSpecSchema).min(1).max(SCENE_LIMITS.MAX_SCENES),
  summary: z.string().max(280),
  warnings: z.array(ParseWarningSchema).default([]),
});
export type SceneIR = z.infer<typeof SceneIRSchema>;

export type ParseDiagnostics = {
  normalizedPrompt: string;
  clauseCount: number;
  matchedTemplate: EducationalTemplateId | null;
  estimatedDurationSec: number;
  unsupportedSegments: string[];
};

export type ParseResult =
  | {
      ok: true;
      sceneIR: SceneIR;
      diagnostics: ParseDiagnostics;
    }
  | {
      ok: false;
      error: string;
      unsupportedSegments: string[];
      suggestions: string[];
    };

export function getPresetSettings(preset: RenderPresetId = "480p15"): RenderSettings {
  const spec = RENDER_PRESETS[preset];
  return {
    preset,
    width: spec.width,
    height: spec.height,
    fps: spec.fps,
  };
}
