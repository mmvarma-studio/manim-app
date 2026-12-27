import { normalizeText } from "./normalize";
import type { ActionType, Category, Direction, EducationalTemplateId, ObjectType } from "./schema";
import { type Token, splitIntoClauses, tokenize } from "./tokenize";
import {
  EDUCATIONAL_KEYWORDS,
  FILLER_WORDS,
  PRONOUNS,
  resolveColorHex,
  resolveSizeScale,
} from "./vocabulary";

export type ParsedClause = {
  rawText: string;
  action?: ActionType;
  objectType?: ObjectType;
  colorHex?: string;
  scale?: number;
  direction?: Direction;
  distance?: number;
  durationSec?: number;
  angleDeg?: number;
  factor?: number;
  labelSides?: boolean;
  refersToPrevious: boolean;
  quotedText?: string;
  equationExpr?: string;
  unrecognizedWords: string[];
};

export type ParsedIntent = {
  originalPrompt: string;
  normalizedPrompt: string;
  suggestedCategory: Category;
  matchedTemplate: EducationalTemplateId | null;
  equationExpr?: string;
  clauses: ParsedClause[];
  unsupportedSegments: string[];
};

// Strictly allow safe math characters and a small allowlist of LaTeX commands.
const ALLOWED_LATEX_COMMANDS = new Set([
  "frac",
  "sqrt",
  "cdot",
  "times",
  "div",
  "pm",
  "pi",
  "theta",
  "alpha",
  "beta",
  "gamma",
  "leq",
  "geq",
  "neq",
  "approx",
  "text",
  "left",
  "right",
]);

const DANGEROUS_LATEX_REGEX =
  /\\(?:input|include|write|read|openin|openout|immediate|catcode|def|let|newcommand|renewcommand|usepackage|href|url|directlua|special)\b/i;

export function isSafeMathExpression(expr: string): boolean {
  if (!expr || expr.length > 160) return false;
  if (DANGEROUS_LATEX_REGEX.test(expr)) return false;

  // Check every backslash command against allowlist
  const cmdRegex = /\\([a-zA-Z]+)/g;
  let match: RegExpExecArray | null = cmdRegex.exec(expr);
  while (match !== null) {
    const cmd = match[1];
    if (!cmd || !ALLOWED_LATEX_COMMANDS.has(cmd)) {
      return false;
    }
    match = cmdRegex.exec(expr);
  }

  // Only allow safe math characters
  return /^[a-zA-Z0-9\s+\-*/=^_{}()[\].,<>|\\:]+$/.test(expr);
}

/**
 * Extracts a clean mathematical equation or arithmetic expression from a prompt.
 */
export function extractEquationExpression(text: string): string | undefined {
  // Match math terms joined by arithmetic operators around "=" (avoiding leading prose words).
  const term = String.raw`(?:\d+(?:\.\d+)?|[a-zA-Z](?:\^[0-9a-zA-Z]+)?|\([^()]{1,24}\))`;
  const coeffTerm = String.raw`(?:\d*\s*${term})`;
  const expr = String.raw`${coeffTerm}(?:\s*[+\-*/]\s*${coeffTerm})*`;
  const eqRegex = new RegExp(
    String.raw`(?:^|[\s:;,"])(${coeffTerm}\s*[+\-*/]\s*${expr}\s*=\s*-?${expr})(?:$|[\s.,;!"])`,
  );
  const eqMatch = eqRegex.exec(text);
  if (eqMatch && eqMatch[1]) {
    const cleaned = eqMatch[1].replace(/\s+/g, " ").trim();
    if (isSafeMathExpression(cleaned)) {
      return cleaned;
    }
  }

  // Simpler single equality like "x = 5"
  const simpleMatch = /\b([a-zA-Z0-9^_]+\s*=\s*-?[a-zA-Z0-9^_]+)\b/.exec(text);
  if (simpleMatch && simpleMatch[1]) {
    const cleaned = simpleMatch[1].replace(/\s+/g, " ").trim();
    if (isSafeMathExpression(cleaned)) {
      return cleaned;
    }
  }

  return undefined;
}

/**
 * Converts a normalized math expression into clean LaTeX for Manim MathTex.
 */
export function toSafeLatex(expr: string): string {
  return expr
    .replace(/\*/g, " \\times ")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Converts a math expression into readable Unicode plain text for fallback rendering.
 */
export function toUnicodeMath(expr: string): string {
  return expr
    .replace(/\\times/g, "×")
    .replace(/\\cdot/g, "·")
    .replace(/\\div/g, "÷")
    .replace(/\\pi/g, "π")
    .replace(/\\theta/g, "θ")
    .replace(/\\sqrt\{([^}]+)\}/g, "√($1)")
    .replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, "($1/$2)")
    .replace(/\^2/g, "²")
    .replace(/\^3/g, "³")
    .replace(/\*/g, "×")
    .replace(/\s+/g, " ")
    .trim();
}

function detectEducationalTemplate(lower: string, equationExpr?: string): EducationalTemplateId | null {
  if (EDUCATIONAL_KEYWORDS.pythagorean.some((kw) => lower.includes(kw))) {
    return "pythagorean_theorem";
  }

  const asksLabelSides =
    EDUCATIONAL_KEYWORDS.labelSides.some((kw) => lower.includes(kw)) ||
    (lower.includes("label") && lower.includes("side") && lower.includes("triangle"));
  if (asksLabelSides) {
    return "triangle_side_labels";
  }

  if (
    equationExpr &&
    (EDUCATIONAL_KEYWORDS.equation.some((kw) => lower.includes(kw)) ||
      lower.includes("show") ||
      lower.includes("explain") ||
      lower.includes("display"))
  ) {
    return "arithmetic_equation";
  }

  return null;
}

function parseClause(tokens: Token[], fullNormalized: string): ParsedClause {
  const start = tokens[0]?.start ?? 0;
  const end = tokens[tokens.length - 1]?.end ?? fullNormalized.length;
  const rawText = fullNormalized.slice(start, end).trim();
  const rawLower = rawText.toLowerCase();

  const clause: ParsedClause = {
    rawText,
    refersToPrevious: false,
    unrecognizedWords: [],
  };

  // Detect "label its sides" / "label sides"
  if (rawLower.includes("label") && (rawLower.includes("side") || rawLower.includes("edge"))) {
    clause.labelSides = true;
    clause.action = "label_sides";
    clause.refersToPrevious = true;
  }

  for (let i = 0; i < tokens.length; i += 1) {
    const token = tokens[i];
    if (!token) continue;

    switch (token.kind) {
      case "ACTION": {
        if (!clause.action) {
          clause.action = token.value as ActionType;
        }
        break;
      }
      case "OBJECT": {
        if (!clause.objectType) {
          clause.objectType = token.value as ObjectType;
        }
        break;
      }
      case "COLOR": {
        if (!clause.colorHex) {
          clause.colorHex = resolveColorHex(token.value);
        }
        break;
      }
      case "SIZE": {
        if (clause.scale === undefined) {
          clause.scale = resolveSizeScale(token.value);
        }
        break;
      }
      case "DIRECTION": {
        if (!clause.direction) {
          clause.direction = token.value as Direction;
        }
        break;
      }
      case "DURATION": {
        const val = Number.parseFloat(token.value);
        if (Number.isFinite(val) && val >= 0.1 && val <= 10) {
          clause.durationSec = val;
        }
        break;
      }
      case "QUOTED_TEXT": {
        if (!clause.quotedText) {
          clause.quotedText = token.value;
        }
        break;
      }
      case "NUMBER": {
        const num = Number.parseFloat(token.value);
        const nextWord = tokens[i + 1]?.value;
        if (clause.action === "rotate" && Number.isFinite(num)) {
          clause.angleDeg = num;
        } else if (
          clause.action === "move" &&
          Number.isFinite(num) &&
          (nextWord === "unit" || nextWord === "units" || nextWord === "step" || nextWord === "steps" || !clause.distance)
        ) {
          clause.distance = Math.min(Math.max(Math.abs(num), 0.2), 6);
        } else if (clause.action === "scale" && Number.isFinite(num) && num > 0) {
          clause.factor = Math.min(Math.max(num, 0.2), 4);
        }
        break;
      }
      case "WORD": {
        if (PRONOUNS.has(token.value)) {
          clause.refersToPrevious = true;
        } else if (
          !FILLER_WORDS.has(token.value) &&
          token.value !== "side" &&
          token.value !== "sides" &&
          token.value !== "edge" &&
          token.value !== "edges" &&
          token.value !== "unit" &&
          token.value !== "units" &&
          token.value !== "step" &&
          token.value !== "steps" &&
          token.value !== "degree" &&
          token.value !== "degrees" &&
          token.value !== "label" &&
          token.value !== "theorem" &&
          token.value !== "pythagorean" &&
          token.value !== "pythagoras"
        ) {
          clause.unrecognizedWords.push(token.raw);
        }
        break;
      }
      default:
        break;
    }
  }

  const eq = extractEquationExpression(rawText);
  if (eq) {
    clause.equationExpr = eq;
  }

  return clause;
}

/**
 * Deterministic rule-based parser converting natural-language text into ParsedIntent.
 */
export function parsePrompt(prompt: string, forcedCategory?: Category): ParsedIntent {
  const norm = normalizeText(prompt);
  const tokens = tokenize(norm.normalized);
  const rawClauses = splitIntoClauses(tokens);
  const equationExpr = extractEquationExpression(norm.normalized);
  const matchedTemplate = detectEducationalTemplate(norm.lowercase, equationExpr);

  const clauses = rawClauses.map((clauseTokens) => parseClause(clauseTokens, norm.normalized));

  const unsupportedSegments: string[] = [];
  if (!matchedTemplate) {
    for (const clause of clauses) {
      const hasActionable =
        clause.action !== undefined ||
        clause.objectType !== undefined ||
        clause.labelSides === true ||
        clause.equationExpr !== undefined ||
        clause.quotedText !== undefined;
      if (!hasActionable && clause.rawText.length > 0) {
        unsupportedSegments.push(clause.rawText);
      }
    }
  }

  const suggestedCategory: Category =
    forcedCategory ?? (matchedTemplate !== null ? "educational" : "general");

  return {
    originalPrompt: norm.original,
    normalizedPrompt: norm.normalized,
    suggestedCategory,
    matchedTemplate,
    equationExpr,
    clauses,
    unsupportedSegments,
  };
}
