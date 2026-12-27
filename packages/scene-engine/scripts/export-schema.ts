import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { exportSceneIRJsonSchema } from "../src/index";

const __dirname = dirname(fileURLToPath(import.meta.url));
const schema = exportSceneIRJsonSchema();
const outPath = resolve(__dirname, "../scene-ir.schema.json");
mkdirSync(dirname(outPath), { recursive: true });
writeFileSync(outPath, `${JSON.stringify(schema, null, 2)}\n`, "utf8");
console.log(`Exported SceneIR JSON Schema -> ${outPath}`);
