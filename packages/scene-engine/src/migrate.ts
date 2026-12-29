import {
  DEFAULT_EXPORT_PROFILE,
  SCENE_DSL_V2_VERSION,
  SceneDslV2Schema,
  type SceneDslV2,
} from "./dsl-v2";
import type { SceneIR, SceneObject } from "./schema";

function mapObjectTypeToAssetId(obj: SceneObject): string {
  switch (obj.type) {
    case "text":
      return "text";
    case "equation":
      return "equation";
    case "graph":
      return "bar_chart";
    default:
      return obj.type;
  }
}

/**
 * Lossless upconverter from legacy SceneIR v1.0 to canonical Scene DSL v2.0.
 */
export function upgradeV1ToV2(ir: SceneIR): SceneDslV2 {
  const scenes = ir.scenes.map((scene, idx) => {
    const objects = scene.objects.map((obj, oIdx) => ({
      id: obj.id,
      assetId: mapObjectTypeToAssetId(obj),
      category:
        obj.type === "stickman" ? "characters" : obj.type === "graph" ? "diagrams" : "geometry",
      label:
        obj.type === "text"
          ? obj.text
          : obj.type === "equation"
            ? obj.fallbackText
            : obj.label ?? obj.id,
      continuityKey: obj.id,
      color: obj.color,
      fillOpacity: obj.fillOpacity,
      strokeColor: obj.color,
      strokeWidth: obj.strokeWidth,
      text:
        obj.type === "text"
          ? obj.text
          : obj.type === "equation"
            ? obj.fallbackText
            : undefined,
      latex: obj.type === "equation" ? obj.latex : undefined,
      fontSize: "fontSize" in obj ? obj.fontSize : undefined,
      transform: {
        position: obj.position,
        rotationDeg: 0,
        scale: obj.scale,
        opacity: 1,
        zIndex: oIdx + 1,
      },
      keyframes: [],
      visibleFromSec: 0,
      provenance: {
        source: "explicit" as const,
        score: 100,
        reasons: ["migrated_from_v1"],
      },
      metadata: { v1Type: obj.type },
    }));

    let cursor = 0;
    const actions = scene.actions.map((action) => {
      const startSec = cursor + action.delay;
      cursor = startSec + action.duration;
      return {
        id: action.id,
        type: action.type,
        targetId: action.type === "wait" ? undefined : action.targetId,
        targetIds: action.type === "wait" ? [] : [action.targetId],
        targetObjectId: action.targetObjectId,
        startSec: Number(startSec.toFixed(2)),
        durationSec: action.duration,
        easing: "smooth" as const,
        params: {
          ...(action.direction ? { direction: action.direction } : {}),
          ...(action.distance !== undefined ? { distance: action.distance } : {}),
          ...(action.angleDeg !== undefined ? { angleDeg: action.angleDeg } : {}),
          ...(action.factor !== undefined ? { scaleFactor: action.factor } : {}),
          ...(action.text ? { text: action.text } : {}),
          ...(action.color ? { color: action.color } : {}),
          ...(action.sideLabels ? { sideLabels: action.sideLabels } : {}),
        },
      };
    });

    const durationSec = Math.max(2.0, Number((cursor + scene.holdDuration).toFixed(2)));
    const narration = scene.caption ?? "";
    return {
      id: scene.id,
      role: idx === 0 ? ("demonstration" as const) : ("step_by_step" as const),
      title: scene.title || `Scene ${idx + 1}`,
      description: "",
      engine: "manim" as const,
      templateKind: scene.templateId,
      environment: "clean_math" as const,
      durationSec,
      transitionOut: "fade" as const,
      transitionDurationSec: 0.4,
      objects,
      actions,
      camera: { mode: "auto" as const, keyframes: [] },
      narration,
      dialogue: [],
      subtitles: narration
        ? [
            {
              id: `${scene.id}_sub_1`,
              startSec: 0,
              endSec: durationSec,
              text: narration,
              language: "en" as const,
            },
          ]
        : [],
      audioCues: [],
      markers: [],
      mathData: {},
    };
  });

  return SceneDslV2Schema.parse({
    dslVersion: SCENE_DSL_V2_VERSION,
    title: ir.title,
    prompt: ir.prompt,
    language: "en",
    subject: ir.category === "educational" ? "mathematics" : "general_science",
    style: ir.category === "educational" ? "math_viz" : "minimalist_diagram",
    defaultEnvironment: "clean_math",
    exportProfile: {
      ...DEFAULT_EXPORT_PROFILE,
      width: ir.settings.width,
      height: ir.settings.height,
      fps: ir.settings.fps,
    },
    scenes,
    relationships: [],
    validation: {
      ok: true,
      fidelity: "exact",
      checks: [
        {
          id: "v1_migrated",
          passed: true,
          fidelity: "exact",
          message: "Upconverted from SceneIR v1.0",
        },
      ],
      warnings: ir.warnings.map((w) => w.message),
      approximations: [],
      unsupportedParts: [],
    },
    knowledgeVersion: "1.0.0",
    policy: "strict_no_ai",
  });
}

/**
 * Deterministic check whether an arbitrary parsed JSON object is v2 DSL or v1 IR.
 */
export function ensureSceneDslV2(input: unknown): SceneDslV2 {
  if (
    input &&
    typeof input === "object" &&
    "dslVersion" in input &&
    (input as { dslVersion?: string }).dslVersion === "2.0"
  ) {
    return SceneDslV2Schema.parse(input);
  }
  return upgradeV1ToV2(input as SceneIR);
}
