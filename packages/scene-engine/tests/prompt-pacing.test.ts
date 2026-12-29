import { describe, expect, it } from "vitest";

import {
  MAX_SCRIPT_SCENES,
  estimatePromptPacing,
  estimateSceneDurationSec,
} from "../src/prompt-pacing";

describe("estimatePromptPacing", () => {
  it("keeps short prompts as a single scene with minimum 4s duration", () => {
    const res = estimatePromptPacing("Explain gravity using a falling apple.");
    expect(res.mode).toBe("single");
    expect(res.sceneCount).toBe(1);
    expect(res.estimatedDurationSec).toBeGreaterThanOrEqual(4);
  });

  it("splits explicit # SCENE N headers and matches reading-paced duration", () => {
    const script = `# SCENE 1: Intro
Show numbers organized in a matrix grid for students.

# SCENE 2: Rows and Columns
Highlight each row and column clearly with bright colors.`;
    const res = estimatePromptPacing(script);
    expect(res.mode).toBe("explicit_headers");
    expect(res.sceneCount).toBe(2);
    expect(res.estimatedDurationSec).toBeGreaterThan(8);
  });

  it("splits plain numbered and bullet lists, while skipping pure data KV chart lists", () => {
    const bullets = [
      "- Evaporation turns water into vapor under sunlight.",
      "- Condensation cools vapor into clouds.",
      "- Precipitation brings rain back to Earth.",
    ].join("\n");
    const bRes = estimatePromptPacing(bullets);
    expect(bRes.mode).toBe("list_items");
    expect(bRes.sceneCount).toBe(3);

    const chartData = [
      "Show a bar graph of fruits:",
      "- Apple: 8",
      "- Banana: 5",
      "- Orange: 6",
      "- Mango: 10",
    ].join("\n");
    const cRes = estimatePromptPacing(chartData);
    expect(cRes.mode).toBe("single");
    expect(cRes.sceneCount).toBe(1);
  });

  it("splits blank-line paragraphs and long unheaded prose", () => {
    const multiPara = [
      "Gravity pulls objects down toward Earth.",
      "",
      "Electric circuits need a closed loop to carry current.",
      "",
      "Atoms have protons and neutrons in their nucleus.",
    ].join("\n");
    const pRes = estimatePromptPacing(multiPara);
    expect(pRes.mode).toBe("paragraphs");
    expect(pRes.sceneCount).toBe(3);

    const longProse =
      "Gravity is a fundamental force that attracts any two objects with mass toward one another. " +
      "On Earth, gravity gives objects their weight and keeps our atmosphere safely in place. " +
      "When an apple detaches from a tree branch, gravity accelerates it steadily downward. " +
      "Without air resistance, a feather and a bowling ball would hit the ground together. " +
      "This same force also keeps the Moon orbiting around Earth every single month. " +
      "Farther out in space, the Sun's massive gravity holds all eight planets in smooth orbits.";
    const sRes = estimatePromptPacing(longProse);
    expect(sRes.mode).toBe("sentences");
    expect(sRes.sceneCount).toBeGreaterThanOrEqual(2);
    expect(sRes.estimatedDurationSec).toBeGreaterThan(20);
  });

  it("caps at MAX_SCRIPT_SCENES = 40 and clamps scene durations between 4s and 25s", () => {
    expect(MAX_SCRIPT_SCENES).toBe(40);
    const many = Array.from(
      { length: 45 },
      (_, i) => `# SCENE ${i + 1}: Part ${i + 1}\nExplain topic ${i + 1}.`,
    ).join("\n\n");
    const res = estimatePromptPacing(many);
    expect(res.sceneCount).toBe(40);
    expect(estimateSceneDurationSec("hi")).toBe(4);
    expect(estimateSceneDurationSec("word ".repeat(200))).toBe(25);
  });
});
