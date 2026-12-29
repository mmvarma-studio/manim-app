import { z } from "zod";

import { parsePrompt } from "./parser";
import { planEducationalScene } from "./planners/educational";
import { planGeneralScene } from "./planners/general";
import {
  type Category,
  type ParseResult,
  type RenderPresetId,
  SCENE_LIMITS,
  SceneIRSchema,
  getPresetSettings,
} from "./schema";
import { validateSceneIR } from "./validate";
import { SUPPORTED_EXAMPLES } from "./vocabulary";

export * from "./schema";
export * from "./dsl-v2";
export * from "./migrate";
export * from "./normalize";
export * from "./tokenize";
export * from "./vocabulary";
export * from "./parser";
export * from "./prompt-pacing";
export * from "./validate";
export { planGeneralScene } from "./planners/general";
export { planEducationalScene } from "./planners/educational";

export type PlanPromptOptions = {
  category?: Category;
  preset?: RenderPresetId;
};

/**
 * Main deterministic entry point: converts a natural-language prompt into
 * a validated JSON SceneIR with zero AI/LLM dependencies.
 */
export function planPromptToSceneIR(
  prompt: string,
  options: PlanPromptOptions = {},
): ParseResult {
  const trimmed = prompt.trim();
  if (trimmed.length === 0) {
    return {
      ok: false,
      error: "Please enter an animation prompt.",
      unsupportedSegments: [],
      suggestions: [...SUPPORTED_EXAMPLES],
    };
  }

  if (trimmed.length > SCENE_LIMITS.MAX_PROMPT_LENGTH) {
    return {
      ok: false,
      error: `Prompt exceeds maximum length of ${SCENE_LIMITS.MAX_PROMPT_LENGTH} characters.`,
      unsupportedSegments: [],
      suggestions: ["Shorten your prompt or split it into simpler clauses."],
    };
  }

  const intent = parsePrompt(trimmed, options.category);
  const settings = getPresetSettings(options.preset ?? "480p15");
  const effectiveCategory: Category = options.category ?? intent.suggestedCategory;

  const sceneIR =
    effectiveCategory === "educational" && intent.matchedTemplate !== null
      ? planEducationalScene(intent, settings)
      : intent.matchedTemplate === "pythagorean_theorem" ||
          intent.matchedTemplate === "arithmetic_equation" ||
          intent.matchedTemplate === "triangle_side_labels"
        ? planEducationalScene(intent, settings)
        : effectiveCategory === "educational"
          ? planEducationalScene(intent, settings)
          : planGeneralScene(intent, settings);

  // If general planner yielded zero objects, return actionable error & suggestions
  const totalObjects = sceneIR.scenes.reduce((sum, s) => sum + s.objects.length, 0);
  if (totalObjects === 0) {
    return {
      ok: false,
      error: "No supported shapes, equations, or animation instructions were recognized.",
      unsupportedSegments: intent.unsupportedSegments,
      suggestions: [...SUPPORTED_EXAMPLES],
    };
  }

  const validation = validateSceneIR(sceneIR);
  if (!validation.ok) {
    return {
      ok: false,
      error: validation.errors.join(" "),
      unsupportedSegments: intent.unsupportedSegments,
      suggestions: [...SUPPORTED_EXAMPLES],
    };
  }

  return {
    ok: true,
    sceneIR: validation.sceneIR,
    diagnostics: {
      normalizedPrompt: intent.normalizedPrompt,
      clauseCount: intent.clauses.length,
      matchedTemplate: intent.matchedTemplate,
      estimatedDurationSec: validation.estimatedDurationSec,
      unsupportedSegments: intent.unsupportedSegments,
    },
  };
}

/**
 * Exports the SceneIR v1 JSON Schema for cross-language verification with Pydantic.
 */
export function exportSceneIRJsonSchema(): Record<string, unknown> {
  return z.toJSONSchema(SceneIRSchema) as Record<string, unknown>;
}
