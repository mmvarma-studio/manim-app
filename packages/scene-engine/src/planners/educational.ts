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

function buildTriangleSideLabelsScene(intent: ParsedIntent, settings: RenderSettings): SceneIR {
  const triColor =
    intent.clauses.find((c) => c.colorHex)?.colorHex ?? DEFAULT_COLORS.primary;

  const objects: SceneObject[] = [
    {
      id: "title_text",
      type: "text",
      text: "Triangle & Its Sides",
      fontSize: 38,
      color: DEFAULT_COLORS.foreground,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, 3.0, 0],
    },
    {
      id: "triangle_main",
      type: "triangle",
      color: triColor,
      fillOpacity: 0.2,
      strokeWidth: 5,
      scale: 1,
      position: [0, -0.1, 0],
      sideLength: 3.6,
      rightTriangle: false,
      legA: 2.4,
      legB: 3.2,
      showRightAngle: false,
      sideLabels: ["a", "b", "c"],
    },
    {
      id: "summary_text",
      type: "text",
      text: "A triangle has 3 sides: a, b, and c.",
      fontSize: 28,
      color: DEFAULT_COLORS.accent,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, -2.9, 0],
    },
  ];

  const actions: SceneAction[] = [
    { id: "act_1", type: "show", targetId: "title_text", duration: 0.7, delay: 0 },
    { id: "act_2", type: "draw", targetId: "triangle_main", duration: 1.4, delay: 0.1 },
    {
      id: "act_3",
      type: "label_sides",
      targetId: "triangle_main",
      duration: 1.2,
      delay: 0.2,
      sideLabels: ["a", "b", "c"],
    },
    { id: "act_4", type: "highlight", targetId: "triangle_main", duration: 0.9, delay: 0.2 },
    { id: "act_5", type: "show", targetId: "summary_text", duration: 0.8, delay: 0.1 },
  ];

  return {
    version: SCENE_IR_VERSION,
    category: "educational",
    prompt: intent.originalPrompt,
    title: "Triangle & Its Sides",
    backgroundColor: DEFAULT_COLORS.background,
    settings,
    scenes: [
      {
        id: "scene_triangle_labels",
        title: "Draw a Triangle and Label Its Sides",
        templateId: "triangle_side_labels",
        objects,
        actions,
        caption: "Each edge is labeled sequentially: a, b, and c.",
        holdDuration: 1.2,
      },
    ],
    summary: "Educational geometry lesson introducing a triangle and labeling sides a, b, and c.",
    warnings: [],
  };
}

function parseSimpleAddition(expr: string): { left: number; right: number; sum: number } | null {
  const m = /^(\d{1,2})\s*\+\s*(\d{1,2})\s*=\s*(\d{1,2})$/.exec(expr.trim());
  if (!m || !m[1] || !m[2] || !m[3]) return null;
  const left = Number.parseInt(m[1], 10);
  const right = Number.parseInt(m[2], 10);
  const sum = Number.parseInt(m[3], 10);
  if (left + right === sum && left <= 8 && right <= 8 && sum <= 12) {
    return { left, right, sum };
  }
  return null;
}

function buildArithmeticEquationScene(intent: ParsedIntent, settings: RenderSettings): SceneIR {
  const expr = intent.equationExpr ?? "2 + 3 = 5";
  const addInfo = parseSimpleAddition(expr);
  const latex = toSafeLatex(expr);
  const fallback = toUnicodeMath(expr);

  const objects: SceneObject[] = [
    {
      id: "eq_title",
      type: "text",
      text: addInfo ? "Visual Addition" : "Equation",
      fontSize: 38,
      color: DEFAULT_COLORS.foreground,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, 2.9, 0],
    },
    {
      id: "eq_main",
      type: "equation",
      latex,
      fallbackText: fallback,
      fontSize: 72,
      color: DEFAULT_COLORS.foreground,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, addInfo ? 0.9 : 0.2, 0],
    },
  ];

  const actions: SceneAction[] = [
    { id: "act_1", type: "show", targetId: "eq_title", duration: 0.6, delay: 0 },
    { id: "act_2", type: "draw", targetId: "eq_main", duration: 1.5, delay: 0.15 },
  ];

  let actIdx = 2;

  // Add concrete visual counters for small verified additions like 2 + 3 = 5
  if (addInfo) {
    const gap = 0.65;
    const totalWidth = (addInfo.left + addInfo.right + 1) * gap;
    const startX = -totalWidth / 2 + gap / 2;

    for (let i = 0; i < addInfo.left; i += 1) {
      const id = `dot_l_${i + 1}`;
      objects.push({
        id,
        type: "dot",
        radius: 0.2,
        color: DEFAULT_COLORS.primary,
        fillOpacity: 1,
        strokeWidth: 2,
        scale: 1,
        position: [startX + i * gap, -1.0, 0],
      });
      actIdx += 1;
      actions.push({ id: `act_${actIdx}`, type: "create", targetId: id, duration: 0.25, delay: 0.04 });
    }

    const plusX = startX + addInfo.left * gap;
    objects.push({
      id: "counter_plus",
      type: "text",
      text: "+",
      fontSize: 40,
      color: DEFAULT_COLORS.foreground,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [plusX, -1.0, 0],
    });
    actIdx += 1;
    actions.push({ id: `act_${actIdx}`, type: "show", targetId: "counter_plus", duration: 0.25, delay: 0.05 });

    for (let j = 0; j < addInfo.right; j += 1) {
      const id = `dot_r_${j + 1}`;
      objects.push({
        id,
        type: "dot",
        radius: 0.2,
        color: DEFAULT_COLORS.secondary,
        fillOpacity: 1,
        strokeWidth: 2,
        scale: 1,
        position: [plusX + (j + 1) * gap, -1.0, 0],
      });
      actIdx += 1;
      actions.push({ id: `act_${actIdx}`, type: "create", targetId: id, duration: 0.25, delay: 0.04 });
    }
  }

  objects.push({
    id: "eq_summary",
    type: "text",
    text: addInfo
      ? `${addInfo.left} and ${addInfo.right} combine to make ${addInfo.sum}.`
      : `Result: ${fallback}`,
    fontSize: 28,
    color: DEFAULT_COLORS.accent,
    fillOpacity: 1,
    strokeWidth: 2,
    scale: 1,
    position: [0, -2.8, 0],
  });

  actIdx += 1;
  actions.push({ id: `act_${actIdx}`, type: "highlight", targetId: "eq_main", duration: 0.9, delay: 0.2 });
  actIdx += 1;
  actions.push({ id: `act_${actIdx}`, type: "show", targetId: "eq_summary", duration: 0.8, delay: 0.1 });

  return {
    version: SCENE_IR_VERSION,
    category: "educational",
    prompt: intent.originalPrompt,
    title: `Equation: ${fallback}`,
    backgroundColor: DEFAULT_COLORS.background,
    settings,
    scenes: [
      {
        id: "scene_equation",
        title: `Show ${fallback}`,
        templateId: "arithmetic_equation",
        objects,
        actions,
        caption: fallback,
        holdDuration: 1.4,
      },
    ],
    summary: `Step-by-step equation animation for ${fallback}${addInfo ? " with visual counters" : ""}.`,
    warnings: [],
  };
}

function buildPythagoreanTheoremScene(intent: ParsedIntent, settings: RenderSettings): SceneIR {
  const objects: SceneObject[] = [
    {
      id: "pyth_title",
      type: "text",
      text: "Pythagorean Theorem",
      fontSize: 40,
      color: DEFAULT_COLORS.foreground,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, 3.05, 0],
    },
    {
      id: "right_triangle",
      type: "triangle",
      color: DEFAULT_COLORS.primary,
      fillOpacity: 0.22,
      strokeWidth: 5,
      scale: 1,
      position: [-2.6, -0.2, 0],
      sideLength: 3.0,
      rightTriangle: true,
      legA: 2.1,
      legB: 2.8,
      showRightAngle: true,
      sideLabels: ["a = 3", "b = 4", "c = 5"],
    },
    {
      id: "pyth_formula",
      type: "equation",
      latex: "a^2 + b^2 = c^2",
      fallbackText: "a² + b² = c²",
      fontSize: 50,
      color: DEFAULT_COLORS.accent,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [2.7, 1.15, 0],
    },
    {
      id: "pyth_sub",
      type: "equation",
      latex: "3^2 + 4^2 = 5^2",
      fallbackText: "3² + 4² = 5²",
      fontSize: 46,
      color: DEFAULT_COLORS.foreground,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [2.7, 0.0, 0],
    },
    {
      id: "pyth_eval",
      type: "equation",
      latex: "9 + 16 = 25",
      fallbackText: "9 + 16 = 25",
      fontSize: 48,
      color: DEFAULT_COLORS.secondary,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [2.7, -1.15, 0],
    },
    {
      id: "pyth_summary",
      type: "text",
      text: "In any right triangle, the square of the hypotenuse equals the sum of the legs' squares.",
      fontSize: 22,
      color: DEFAULT_COLORS.muted,
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, -3.05, 0],
    },
  ];

  const actions: SceneAction[] = [
    { id: "act_1", type: "show", targetId: "pyth_title", duration: 0.7, delay: 0 },
    { id: "act_2", type: "draw", targetId: "right_triangle", duration: 1.5, delay: 0.15 },
    {
      id: "act_3",
      type: "label_sides",
      targetId: "right_triangle",
      duration: 1.2,
      delay: 0.2,
      sideLabels: ["a = 3", "b = 4", "c = 5"],
    },
    { id: "act_4", type: "draw", targetId: "pyth_formula", duration: 1.2, delay: 0.25 },
    { id: "act_5", type: "draw", targetId: "pyth_sub", duration: 1.1, delay: 0.25 },
    { id: "act_6", type: "draw", targetId: "pyth_eval", duration: 1.1, delay: 0.25 },
    { id: "act_7", type: "highlight", targetId: "pyth_eval", duration: 0.9, delay: 0.2 },
    { id: "act_8", type: "show", targetId: "pyth_summary", duration: 0.9, delay: 0.15 },
  ];

  return {
    version: SCENE_IR_VERSION,
    category: "educational",
    prompt: intent.originalPrompt,
    title: "Pythagorean Theorem",
    backgroundColor: DEFAULT_COLORS.background,
    settings,
    scenes: [
      {
        id: "scene_pythagorean",
        title: "Pythagorean Theorem Explained",
        templateId: "pythagorean_theorem",
        objects,
        actions,
        caption: "a² + b² = c² demonstrated on a 3-4-5 right triangle.",
        holdDuration: 1.8,
      },
    ],
    summary: "Animated proof overview of the Pythagorean theorem using a 3-4-5 right triangle and step-by-step substitution.",
    warnings: [],
  };
}

/**
 * Deterministic educational planner selecting reusable lesson templates.
 */
export function planEducationalScene(intent: ParsedIntent, settings: RenderSettings): SceneIR {
  switch (intent.matchedTemplate) {
    case "pythagorean_theorem":
      return buildPythagoreanTheoremScene(intent, settings);
    case "triangle_side_labels":
      return buildTriangleSideLabelsScene(intent, settings);
    case "arithmetic_equation":
      return buildArithmeticEquationScene(intent, settings);
    default: {
      // Fallback: if prompt contains a raw equation, still present it neatly
      if (intent.equationExpr) {
        return buildArithmeticEquationScene(intent, settings);
      }
      const warnings: ParseWarning[] = [
        {
          code: "TEMPLATE_NOT_MATCHED",
          message:
            "No specialized educational template matched yet; using general educational layout.",
          segment: intent.originalPrompt,
        },
      ];
      return {
        version: SCENE_IR_VERSION,
        category: "educational",
        prompt: intent.originalPrompt,
        title: "Educational Animation",
        backgroundColor: DEFAULT_COLORS.background,
        settings,
        scenes: [
          {
            id: "scene_edu_fallback",
            title: "Concept Overview",
            templateId: "custom",
            objects: [
              {
                id: "edu_title",
                type: "text",
                text: intent.originalPrompt.slice(0, 64),
                fontSize: 36,
                color: DEFAULT_COLORS.foreground,
                fillOpacity: 1,
                strokeWidth: 2,
                scale: 1,
                position: [0, 0, 0],
              },
            ],
            actions: [{ id: "act_1", type: "show", targetId: "edu_title", duration: 1.2, delay: 0 }],
            holdDuration: 1.2,
          },
        ],
        summary: "Fallback educational scene displaying the requested concept title.",
        warnings,
      };
    }
  }
}
