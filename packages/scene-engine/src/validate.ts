import { isSafeMathExpression } from "./parser";
import { SCENE_LIMITS, SceneIRSchema, type SceneIR } from "./schema";

export type ValidationOutcome =
  | { ok: true; sceneIR: SceneIR; estimatedDurationSec: number }
  | { ok: false; errors: string[] };

/**
 * Validates SceneIR against structural Zod rules, resource limits,
 * reference integrity, and math-expression safety allowlists.
 */
export function validateSceneIR(input: unknown): ValidationOutcome {
  const parsed = SceneIRSchema.safeParse(input);
  if (!parsed.success) {
    return {
      ok: false,
      errors: parsed.error.issues.map((i) => `${i.path.join(".") || "root"}: ${i.message}`),
    };
  }

  const sceneIR = parsed.data;
  const errors: string[] = [];
  let totalDuration = 0;

  for (const scene of sceneIR.scenes) {
    const objectIds = new Set<string>();
    for (const obj of scene.objects) {
      if (objectIds.has(obj.id)) {
        errors.push(`Scene "${scene.id}": duplicate object id "${obj.id}".`);
      }
      objectIds.add(obj.id);

      if (obj.type === "equation") {
        if (!isSafeMathExpression(obj.latex)) {
          errors.push(`Scene "${scene.id}": unsafe or unsupported LaTeX in "${obj.id}".`);
        }
      }
    }

    const actionIds = new Set<string>();
    for (const action of scene.actions) {
      if (actionIds.has(action.id)) {
        errors.push(`Scene "${scene.id}": duplicate action id "${action.id}".`);
      }
      actionIds.add(action.id);

      if (action.type !== "wait" && !objectIds.has(action.targetId)) {
        errors.push(
          `Scene "${scene.id}": action "${action.id}" references missing object "${action.targetId}".`,
        );
      }
      if (action.targetObjectId && !objectIds.has(action.targetObjectId)) {
        errors.push(
          `Scene "${scene.id}": action "${action.id}" references missing targetObjectId "${action.targetObjectId}".`,
        );
      }

      totalDuration += action.duration + action.delay;
    }

    totalDuration += scene.holdDuration;
  }

  if (totalDuration > SCENE_LIMITS.MAX_TOTAL_DURATION_SEC) {
    errors.push(
      `Total estimated duration (${totalDuration.toFixed(1)}s) exceeds limit of ${SCENE_LIMITS.MAX_TOTAL_DURATION_SEC}s.`,
    );
  }

  if (errors.length > 0) {
    return { ok: false, errors };
  }

  return {
    ok: true,
    sceneIR,
    estimatedDurationSec: Number(totalDuration.toFixed(2)),
  };
}
