import { describe, expect, it } from "vitest";

import {
  exportSceneIRJsonSchema,
  isSafeMathExpression,
  normalizeText,
  planPromptToSceneIR,
  tokenize,
  validateSceneIR,
} from "../src/index";

describe("normalizeText", () => {
  it("normalizes unicode operators and collapses whitespace", () => {
    const out = normalizeText("  Show   2 × 3 − 1² = 5  ");
    expect(out.normalized).toBe("Show 2 * 3 - 1^2 = 5");
    expect(out.lowercase).toBe("show 2 * 3 - 1^2 = 5");
  });

  it("extracts quoted strings preserving casing", () => {
    const out = normalizeText('Show text "Hello World"');
    expect(out.quotedStrings).toEqual(["Hello World"]);
  });
});

describe("tokenize", () => {
  it("tokenizes shape, color, action, direction, and clause separators", () => {
    const tokens = tokenize("Create a square and move it to the right.");
    expect(tokens.some((t) => t.kind === "ACTION" && t.value === "create")).toBe(true);
    expect(tokens.some((t) => t.kind === "OBJECT" && t.value === "square")).toBe(true);
    expect(tokens.some((t) => t.kind === "CLAUSE_SEP" && t.value === "and")).toBe(true);
    expect(tokens.some((t) => t.kind === "ACTION" && t.value === "move")).toBe(true);
    expect(tokens.some((t) => t.kind === "DIRECTION" && t.value === "right")).toBe(true);
  });
});

describe("math safety sanitizer", () => {
  it("accepts safe arithmetic and algebra expressions", () => {
    expect(isSafeMathExpression("2 + 3 = 5")).toBe(true);
    expect(isSafeMathExpression("a^2 + b^2 = c^2")).toBe(true);
    expect(isSafeMathExpression("\\frac{1}{2} + \\sqrt{9} = 3.5")).toBe(true);
  });

  it("rejects dangerous LaTeX commands", () => {
    expect(isSafeMathExpression("\\input{/etc/passwd}")).toBe(false);
    expect(isSafeMathExpression("\\write18{calc}")).toBe(false);
    expect(isSafeMathExpression("\\usepackage{shellesc}")).toBe(false);
  });
});

describe("5 milestone prompts", () => {
  it("1. Create a blue circle.", () => {
    const res = planPromptToSceneIR("Create a blue circle.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    expect(res.sceneIR.category).toBe("general");
    const scene = res.sceneIR.scenes[0]!;
    expect(scene.objects).toHaveLength(1);
    expect(scene.objects[0]!.type).toBe("circle");
    expect(scene.objects[0]!.color).toBe("#3B82F6");
    expect(scene.actions[0]!.type).toBe("create");
  });

  it("2. Create a square and move it to the right.", () => {
    const res = planPromptToSceneIR("Create a square and move it to the right.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const scene = res.sceneIR.scenes[0]!;
    expect(scene.objects).toHaveLength(1);
    expect(scene.objects[0]!.type).toBe("square");
    expect(scene.actions.map((a) => a.type)).toEqual(["create", "move"]);
    expect(scene.actions[1]!.direction).toBe("right");
    expect(scene.actions[1]!.targetId).toBe(scene.objects[0]!.id);
  });

  it("3. Draw a triangle and label its sides.", () => {
    const res = planPromptToSceneIR("Draw a triangle and label its sides.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const scene = res.sceneIR.scenes[0]!;
    expect(scene.templateId).toBe("triangle_side_labels");
    expect(scene.objects.some((o) => o.type === "triangle")).toBe(true);
    expect(scene.actions.some((a) => a.type === "label_sides")).toBe(true);
  });

  it("4. Show the equation 2 + 3 = 5.", () => {
    const res = planPromptToSceneIR("Show the equation 2 + 3 = 5.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const scene = res.sceneIR.scenes[0]!;
    expect(scene.templateId).toBe("arithmetic_equation");
    const eq = scene.objects.find((o) => o.type === "equation");
    expect(eq).toBeDefined();
    if (eq && eq.type === "equation") {
      expect(eq.latex).toBe("2 + 3 = 5");
      expect(eq.fallbackText).toBe("2 + 3 = 5");
    }
    // 2 blue dots + 3 green dots
    expect(scene.objects.filter((o) => o.type === "dot")).toHaveLength(5);
  });

  it("5. Explain the Pythagorean theorem using an animated triangle.", () => {
    const res = planPromptToSceneIR("Explain the Pythagorean theorem using an animated triangle.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const scene = res.sceneIR.scenes[0]!;
    expect(scene.templateId).toBe("pythagorean_theorem");
    const tri = scene.objects.find((o) => o.type === "triangle");
    expect(tri && tri.type === "triangle" && tri.rightTriangle).toBe(true);
    expect(scene.objects.filter((o) => o.type === "equation")).toHaveLength(3);
  });
});

describe("validation and error handling", () => {
  it("returns actionable error for empty or unsupported prompts", () => {
    expect(planPromptToSceneIR("   ").ok).toBe(false);
    const bad = planPromptToSceneIR("flurb the quuxly widget");
    expect(bad.ok).toBe(false);
    if (!bad.ok) {
      expect(bad.suggestions.length).toBeGreaterThan(0);
    }
  });

  it("rejects dangling action references", () => {
    const res = planPromptToSceneIR("Create a blue circle.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const tampered = structuredClone(res.sceneIR);
    tampered.scenes[0]!.actions[0]!.targetId = "nonexistent_id";
    expect(validateSceneIR(tampered).ok).toBe(false);
  });

  it("rejects unsafe latex injected into SceneIR", () => {
    const res = planPromptToSceneIR("Show the equation 2 + 3 = 5.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const tampered = structuredClone(res.sceneIR);
    const eq = tampered.scenes[0]!.objects.find((o) => o.type === "equation");
    if (eq && eq.type === "equation") {
      eq.latex = "\\write18{rm -rf /}";
    }
    expect(validateSceneIR(tampered).ok).toBe(false);
  });

  it("exports a valid JSON schema", () => {
    const schema = exportSceneIRJsonSchema();
    expect(schema).toHaveProperty("type", "object");
    expect(schema).toHaveProperty("properties");
  });
});

describe("core Phase 3 general animations", () => {
  it("supports rotate, scale, bounce, and fade actions", () => {
    const res = planPromptToSceneIR(
      "Create a green circle and rotate it 90 degrees and scale it 1.5 and bounce it and fade it.",
    );
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const types = res.sceneIR.scenes[0]!.actions.map((a) => a.type);
    expect(types).toContain("create");
    expect(types).toContain("rotate");
    expect(types).toContain("scale");
    expect(types).toContain("bounce");
    expect(types).toContain("fade");
  });

  it("places multiple shapes without overlapping at origin", () => {
    const res = planPromptToSceneIR("Create a red circle and draw a yellow square.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    const objs = res.sceneIR.scenes[0]!.objects;
    expect(objs).toHaveLength(2);
    expect(objs[0]!.position[0]).not.toBe(objs[1]!.position[0]);
  });

  it("respects custom action duration", () => {
    const res = planPromptToSceneIR("Create a blue circle for 2 seconds.");
    expect(res.ok).toBe(true);
    if (!res.ok) return;
    expect(res.sceneIR.scenes[0]!.actions[0]!.duration).toBe(2);
  });
});
