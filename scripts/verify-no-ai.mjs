#!/usr/bin/env node
/**
 * Deterministic Zero-AI Policy Verification Gate.
 * Scans manifests, dependencies, and source code to guarantee zero AI/LLM/ML
 * packages, models, or cloud AI API integrations exist anywhere in the repo.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { extname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(fileURLToPath(import.meta.url), "../..");

const FORBIDDEN_DEPS = [
  "openai",
  "anthropic",
  "@anthropic-ai/sdk",
  "@google/genai",
  "@google/generative-ai",
  "google-generativeai",
  "langchain",
  "@langchain/core",
  "llamaindex",
  "transformers",
  "@huggingface/transformers",
  "huggingface-hub",
  "torch",
  "pytorch",
  "tensorflow",
  "keras",
  "onnxruntime",
  "onnxruntime-node",
  "onnxruntime-web",
  "spacy",
  "nltk",
  "scikit-learn",
  "sklearn",
  "gensim",
  "stanza",
  "ollama",
  "litellm",
  "elevenlabs",
  "piper-tts",
  "kokoro",
  "whisper",
  "openai-whisper",
  "coqui-tts",
  "ai",
  "@ai-sdk/openai",
  "@ai-sdk/anthropic",
  "@ai-sdk/google",
  "replicate",
  "stability-sdk",
  "diffusers",
];

const FORBIDDEN_IMPORT_RE =
  /^\s*(?:import|from)\s+(openai|anthropic|google\.generativeai|langchain|llamaindex|transformers|torch|tensorflow|keras|onnxruntime|spacy|ollama|litellm|elevenlabs|whisper|diffusers|replicate|huggingface_hub)\b|from\s+["'](?:openai|anthropic|@anthropic-ai\/|@google\/genai|@google\/generative-ai|langchain|llamaindex|@huggingface\/|onnxruntime|@ai-sdk\/|elevenlabs|ollama|replicate)["']|require\(\s*["'](?:openai|anthropic|@anthropic-ai\/|@google\/genai|@google\/generative-ai|langchain|onnxruntime|ollama)["']\s*\)/gm;

const FORBIDDEN_ENV_RE =
  /\b(OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY|GOOGLE_AI_API_KEY|ELEVENLABS_API_KEY|HUGGINGFACE_TOKEN|HF_TOKEN|REPLICATE_API_TOKEN|MISTRAL_API_KEY|GROQ_API_KEY|COHERE_API_KEY|OLLAMA_HOST)\b/g;

const SKIP_DIRS = new Set([
  ".git",
  "node_modules",
  ".venv",
  "venv",
  "__pycache__",
  "dist",
  ".output",
  ".wrangler",
  ".alchemy",
  ".tanstack",
  "target",
  "generated",
  "work",
  "storage",
  "media",
  ".pytest_cache",
]);

const SCAN_EXTS = new Set([".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".rs", ".toml", ".jsonc"]);
const SELF_FILE = resolve(ROOT, "scripts/verify-no-ai.mjs");
const GUARD_ALLOW_FILES = new Set([
  SELF_FILE,
  resolve(ROOT, "services/renderer/engine/security/python_guard.py"),
  resolve(ROOT, "services/renderer/engine/plugins/manager.py"),
  resolve(ROOT, "services/renderer/tests/test_ecosystem_core.py"),
  resolve(ROOT, "services/renderer/tests/test_security_and_plugins.py"),
]);

const violations = [];

function checkPackageJson(fullPath) {
  const rel = relative(ROOT, fullPath);
  const pkg = JSON.parse(readFileSync(fullPath, "utf8"));
  for (const field of ["dependencies", "devDependencies", "optionalDependencies", "peerDependencies"]) {
    const deps = pkg[field];
    if (!deps || typeof deps !== "object") continue;
    for (const name of Object.keys(deps)) {
      if (FORBIDDEN_DEPS.includes(name.toLowerCase())) {
        violations.push(`${rel}: forbidden dependency "${name}" in ${field}`);
      }
    }
  }
}

function checkRequirements(fullPath) {
  const rel = relative(ROOT, fullPath);
  const lines = readFileSync(fullPath, "utf8").split(/\r?\n/);
  lines.forEach((raw, idx) => {
    const line = raw.trim();
    if (!line || line.startsWith("#")) return;
    const pkgName = line.split(/[=<>~!\[\s;@]/)[0]?.toLowerCase() ?? "";
    if (FORBIDDEN_DEPS.includes(pkgName)) {
      violations.push(`${rel}:${idx + 1}: forbidden Python dependency "${pkgName}"`);
    }
  });
}

function checkPyproject(fullPath) {
  const rel = relative(ROOT, fullPath);
  const content = readFileSync(fullPath, "utf8");
  for (const match of content.matchAll(/"([a-zA-Z0-9_.-]+)(?:[=<>~!\[\s;][^"]*)?"/g)) {
    const pkgName = match[1].toLowerCase();
    if (FORBIDDEN_DEPS.includes(pkgName)) {
      violations.push(`${rel}: forbidden pyproject dependency "${pkgName}"`);
    }
  }
}

function walk(dir) {
  for (const entry of readdirSync(dir)) {
    if (SKIP_DIRS.has(entry)) continue;
    const fullPath = join(dir, entry);
    let st;
    try {
      st = statSync(fullPath);
    } catch {
      continue;
    }
    if (st.isDirectory()) {
      walk(fullPath);
      continue;
    }

    const lower = entry.toLowerCase();
    if (lower === "package.json") {
      checkPackageJson(fullPath);
      continue;
    }
    if (lower === "requirements.txt") {
      checkRequirements(fullPath);
      continue;
    }
    if (lower === "pyproject.toml") {
      checkPyproject(fullPath);
      continue;
    }
    if (GUARD_ALLOW_FILES.has(fullPath)) continue;
    if (!SCAN_EXTS.has(extname(lower))) continue;
    if (lower.endsWith(".d.ts")) continue;

    const text = readFileSync(fullPath, "utf8");
    for (const m of text.matchAll(FORBIDDEN_IMPORT_RE)) {
      violations.push(`${relative(ROOT, fullPath)}: forbidden AI/ML import "${m[0].trim()}"`);
    }
    for (const m of text.matchAll(FORBIDDEN_ENV_RE)) {
      violations.push(`${relative(ROOT, fullPath)}: forbidden AI API key env var "${m[1]}"`);
    }
  }
}

walk(ROOT);

if (violations.length > 0) {
  console.error("Zero-AI Policy Verification FAILED:");
  for (const v of violations) {
    console.error(`  - ${v}`);
  }
  process.exit(1);
}

console.log("Zero-AI Policy Verification PASSED: no AI/LLM/ML dependencies, imports, or API keys found.");
