import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { exportSceneDslV2JsonSchema, exportSceneIRJsonSchema } from "../src/index";

const __dirname = dirname(fileURLToPath(import.meta.url));
const v1Path = resolve(__dirname, "../scene-ir.schema.json");
const v2Path = resolve(__dirname, "../scene-dsl-v2.schema.json");
mkdirSync(dirname(v1Path), { recursive: true });
writeFileSync(v1Path, `${JSON.stringify(exportSceneIRJsonSchema(), null, 2)}\n`, "utf8");
writeFileSync(v2Path, `${JSON.stringify(exportSceneDslV2JsonSchema(), null, 2)}\n`, "utf8");
console.log(`Exported SceneIR v1 -> ${v1Path}`);
console.log(`Exported SceneDSL v2 -> ${v2Path}`);
