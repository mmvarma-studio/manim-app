import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { planPromptToSceneIR } from "../src/index";

const __dirname = dirname(fileURLToPath(import.meta.url));

const MILESTONE_PROMPTS = [
  { id: "01_blue_circle", prompt: "Create a blue circle." },
  { id: "02_square_move_right", prompt: "Create a square and move it to the right." },
  { id: "03_triangle_label_sides", prompt: "Draw a triangle and label its sides." },
  { id: "04_equation_2_plus_3", prompt: "Show the equation 2 + 3 = 5." },
  {
    id: "05_pythagorean_theorem",
    prompt: "Explain the Pythagorean theorem using an animated triangle.",
  },
];

const outDir = resolve(__dirname, "../../../services/renderer/storage/milestone_ir");
mkdirSync(outDir, { recursive: true });

for (const item of MILESTONE_PROMPTS) {
  const result = planPromptToSceneIR(item.prompt, { preset: "480p15" });
  if (!result.ok) {
    throw new Error(`Failed to plan "${item.prompt}": ${result.error}`);
  }
  const filePath = resolve(outDir, `${item.id}.json`);
  writeFileSync(filePath, `${JSON.stringify(result.sceneIR, null, 2)}\n`, "utf8");
  console.log(
    `Emitted ${item.id}.json (${result.diagnostics.estimatedDurationSec}s, template=${result.diagnostics.matchedTemplate ?? "none"})`,
  );
}
