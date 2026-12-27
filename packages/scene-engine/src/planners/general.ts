import { type ParsedIntent, toSafeLatex, toUnicodeMath } from "../parser";
import {
  SCENE_IR_VERSION,
  type ParseWarning,
  type RenderSettings,
  type SceneAction,
  type SceneIR,
  type SceneObject,
} from "../schema";
import { DEFAULT_COLORS } from "../vocabulary";

function buildDefaultObject(
  id: string,
  type: SceneObject["type"],
  color: string,
  scale: number,
  position: [number, number, number],
  opts: {
    text?: string;
    equationExpr?: string;
    labelSides?: boolean;
  } = {},
): SceneObject {
  const base = {
    id,
    color,
    fillOpacity: 0.3,
    strokeWidth: 4,
    scale,
    position,
  };

  switch (type) {
    case "circle":
      return { ...base, type: "circle", radius: 1.2 };
    case "square":
      return { ...base, type: "square", sideLength: 2.0 };
    case "rectangle":
      return { ...base, type: "rectangle", width: 2.8, height: 1.6 };
    case "triangle":
      return {
        ...base,
        type: "triangle",
        sideLength: 2.8,
        rightTriangle: false,
        legA: 2.4,
        legB: 3.2,
        showRightAngle: false,
        sideLabels: opts.labelSides ? ["a", "b", "c"] : undefined,
      };
    case "line":
      return { ...base, type: "line", endPosition: [position[0] + 2.5, position[1], 0] };
    case "arrow":
      return { ...base, type: "arrow", endPosition: [position[0] + 2.5, position[1], 0] };
    case "dot":
      return { ...base, type: "dot", radius: 0.14, fillOpacity: 1 };
    case "text":
      return {
        ...base,
        type: "text",
        text: opts.text ?? "Hello Manim",
        fontSize: 40,
        color: color || DEFAULT_COLORS.foreground,
        fillOpacity: 1,
      };
    case "equation": {
      const expr = opts.equationExpr ?? opts.text ?? "2 + 3 = 5";
      return {
        ...base,
        type: "equation",
        latex: toSafeLatex(expr),
        fallbackText: toUnicodeMath(expr),
        fontSize: 56,
        color: DEFAULT_COLORS.foreground,
        fillOpacity: 1,
      };
    }
    case "graph":
      return {
        ...base,
        type: "graph",
        expression: "x",
        xRange: [-4, 4],
        yRange: [-3, 3],
      };
    case "stickman":
      return {
        ...base,
        type: "stickman",
        height: 2.2,
        fillOpacity: 0,
      };
  }
}

/**
 * Deterministic planner for general object/shape/motion animations.
 */
export function planGeneralScene(intent: ParsedIntent, settings: RenderSettings): SceneIR {
  const objects: SceneObject[] = [];
  const actions: SceneAction[] = [];
  const warnings: ParseWarning[] = [];

  let objectCounter = 0;
  let actionCounter = 0;
  let lastObjectId: string | null = null;
  const lastByType = new Map<SceneObject["type"], string>();

  // Pre-scan if a single object is created and then moved horizontally so we can balance start position
  const firstMoveDir = intent.clauses.find((c) => c.action === "move" && c.direction)?.direction;
  const totalCreateCount = intent.clauses.filter(
    (c) => c.objectType !== undefined && (c.action === "create" || c.action === "draw" || c.action === "show" || c.action === undefined),
  ).length;

  for (const clause of intent.clauses) {
    if (clause.objectType) {
      const existingId = lastByType.get(clause.objectType);
      const isModifyOnly =
        existingId !== undefined &&
        clause.action !== undefined &&
        clause.action !== "create" &&
        clause.action !== "draw" &&
        clause.action !== "show";

      if (isModifyOnly && existingId) {
        actionCounter += 1;
        actions.push({
          id: `act_${actionCounter}`,
          type: clause.action!,
          targetId: existingId,
          duration: clause.durationSec ?? 1.2,
          delay: 0,
          direction: clause.direction,
          distance: clause.distance ?? (clause.direction ? 2.5 : undefined),
          angleDeg: clause.angleDeg ?? (clause.action === "rotate" ? 90 : undefined),
          factor: clause.factor ?? (clause.action === "scale" ? 1.5 : undefined),
          sideLabels: clause.labelSides ? ["a", "b", "c"] : undefined,
        });
        lastObjectId = existingId;
        continue;
      }

      objectCounter += 1;
      const objId = `${clause.objectType}_${objectCounter}`;
      let startX = 0;
      if (totalCreateCount === 1 && firstMoveDir === "right") {
        startX = -1.6;
      } else if (totalCreateCount === 1 && firstMoveDir === "left") {
        startX = 1.6;
      } else if (totalCreateCount > 1) {
        const spacing = 3.0;
        const offset = ((objectCounter - 1) - (totalCreateCount - 1) / 2) * spacing;
        startX = Math.max(-4.5, Math.min(4.5, offset));
      }

      const objColor = clause.colorHex ?? DEFAULT_COLORS.primary;
      const obj = buildDefaultObject(objId, clause.objectType, objColor, clause.scale ?? 1.0, [startX, 0, 0], {
        text: clause.quotedText,
        equationExpr: clause.equationExpr,
        labelSides: clause.labelSides,
      });
      objects.push(obj);
      lastObjectId = objId;
      lastByType.set(clause.objectType, objId);

      const createActionType =
        clause.action === "draw"
          ? "draw"
          : clause.action === "show"
            ? "show"
            : "create";
      actionCounter += 1;
      actions.push({
        id: `act_${actionCounter}`,
        type: createActionType,
        targetId: objId,
        duration: clause.durationSec ?? 1.2,
        delay: 0,
      });

      // Handle compound clause like "Create a square and move right" (single clause case)
      if (
        clause.direction &&
        (clause.action === "move" || clause.action === "bounce")
      ) {
        actionCounter += 1;
        actions.push({
          id: `act_${actionCounter}`,
          type: clause.action,
          targetId: objId,
          duration: clause.durationSec ?? 1.2,
          delay: 0.1,
          direction: clause.direction,
          distance: clause.distance ?? 2.8,
        });
      }

      if (clause.labelSides && clause.objectType === "triangle") {
        actionCounter += 1;
        actions.push({
          id: `act_${actionCounter}`,
          type: "label_sides",
          targetId: objId,
          duration: 1.0,
          delay: 0.1,
          sideLabels: ["a", "b", "c"],
        });
      }
      continue;
    }

    // Clause operates on previous subject (e.g., "move it to the right", "label its sides")
    if (lastObjectId && (clause.action || clause.labelSides || clause.direction)) {
      const actionType = clause.labelSides
        ? "label_sides"
        : clause.action ?? (clause.direction ? "move" : "highlight");

      actionCounter += 1;
      actions.push({
        id: `act_${actionCounter}`,
        type: actionType,
        targetId: lastObjectId,
        duration: clause.durationSec ?? (actionType === "move" ? 1.5 : 1.0),
        delay: 0.15,
        direction: clause.direction,
        distance:
          actionType === "move"
            ? clause.distance ?? (totalCreateCount === 1 ? 3.2 : 2.0)
            : clause.distance,
        angleDeg: clause.angleDeg ?? (actionType === "rotate" ? 90 : undefined),
        factor: clause.factor ?? (actionType === "scale" ? 1.4 : undefined),
        sideLabels: clause.labelSides ? ["a", "b", "c"] : undefined,
      });
      continue;
    }

    if (clause.rawText) {
      warnings.push({
        code: "UNSUPPORTED_CLAUSE",
        message: `Could not map clause to a supported animation instruction.`,
        segment: clause.rawText,
      });
    }
  }

  for (const seg of intent.unsupportedSegments) {
    if (!warnings.some((w) => w.segment === seg)) {
      warnings.push({
        code: "UNSUPPORTED_SEGMENT",
        message: "Unrecognized segment skipped.",
        segment: seg,
      });
    }
  }

  const titleText =
    objects.length > 0
      ? intent.originalPrompt.replace(/[.!?]+$/, "").slice(0, 64)
      : "General Animation";

  return {
    version: SCENE_IR_VERSION,
    category: "general",
    prompt: intent.originalPrompt,
    title: titleText,
    backgroundColor: DEFAULT_COLORS.background,
    settings,
    scenes: [
      {
        id: "scene_1",
        title: titleText,
        templateId: "custom",
        objects,
        actions,
        holdDuration: 1.0,
      },
    ],
    summary: `General animation with ${objects.length} object(s) and ${actions.length} action(s).`,
    warnings,
  };
}
