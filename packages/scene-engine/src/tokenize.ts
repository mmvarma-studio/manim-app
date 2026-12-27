import {
  resolveActionType,
  resolveColorHex,
  resolveDirection,
  resolveObjectType,
  resolveSizeScale,
} from "./vocabulary";

export type TokenKind =
  | "WORD"
  | "NUMBER"
  | "OPERATOR"
  | "COLOR"
  | "OBJECT"
  | "ACTION"
  | "DIRECTION"
  | "SIZE"
  | "QUOTED_TEXT"
  | "DURATION"
  | "CLAUSE_SEP";

export type Token = {
  kind: TokenKind;
  raw: string;
  value: string;
  start: number;
  end: number;
};

const DURATION_REGEX = /^(\d+(?:\.\d+)?)\s*(?:s|sec|secs|second|seconds)\b/i;
const NUMBER_REGEX = /^-?\d+(?:\.\d+)?/;
const OPERATOR_REGEX = /^[+\-*/=^()<>]/;
const QUOTED_REGEX = /^"([^"]{1,120})"/;
const WORD_REGEX = /^[a-zA-Z_][a-zA-Z0-9_]*/;

/**
 * Deterministic lexer that converts normalized prompt text into typed tokens.
 */
export function tokenize(input: string): Token[] {
  const tokens: Token[] = [];
  let index = 0;

  while (index < input.length) {
    const ch = input[index];
    if (!ch) break;

    if (/\s/.test(ch)) {
      index += 1;
      continue;
    }

    // Clause separators: punctuation and conjunctions
    if (ch === "." || ch === ";" || ch === ",") {
      tokens.push({
        kind: "CLAUSE_SEP",
        raw: ch,
        value: ch,
        start: index,
        end: index + 1,
      });
      index += 1;
      continue;
    }

    const slice = input.slice(index);

    const quotedMatch = QUOTED_REGEX.exec(slice);
    if (quotedMatch && quotedMatch[1] !== undefined) {
      const raw = quotedMatch[0];
      tokens.push({
        kind: "QUOTED_TEXT",
        raw,
        value: quotedMatch[1],
        start: index,
        end: index + raw.length,
      });
      index += raw.length;
      continue;
    }

    const durationMatch = DURATION_REGEX.exec(slice);
    if (durationMatch && durationMatch[1] !== undefined) {
      const raw = durationMatch[0];
      tokens.push({
        kind: "DURATION",
        raw,
        value: durationMatch[1],
        start: index,
        end: index + raw.length,
      });
      index += raw.length;
      continue;
    }

    // Math minus vs negative number: treat "-3" as operator "-" + number "3" if preceded by value
    const prev = tokens[tokens.length - 1];
    const isBinaryContext =
      prev !== undefined &&
      (prev.kind === "NUMBER" || prev.kind === "WORD" || prev.value === ")");

    if (!isBinaryContext || ch !== "-") {
      const numberMatch = NUMBER_REGEX.exec(slice);
      if (numberMatch && numberMatch[0]) {
        const raw = numberMatch[0];
        tokens.push({
          kind: "NUMBER",
          raw,
          value: raw,
          start: index,
          end: index + raw.length,
        });
        index += raw.length;
        continue;
      }
    }

    const operatorMatch = OPERATOR_REGEX.exec(slice);
    if (operatorMatch && operatorMatch[0]) {
      const raw = operatorMatch[0];
      tokens.push({
        kind: "OPERATOR",
        raw,
        value: raw,
        start: index,
        end: index + raw.length,
      });
      index += raw.length;
      continue;
    }

    const wordMatch = WORD_REGEX.exec(slice);
    if (wordMatch && wordMatch[0]) {
      const raw = wordMatch[0];
      const lower = raw.toLowerCase();

      if (lower === "and" || lower === "then") {
        tokens.push({
          kind: "CLAUSE_SEP",
          raw,
          value: lower,
          start: index,
          end: index + raw.length,
        });
      } else if (resolveColorHex(lower)) {
        tokens.push({
          kind: "COLOR",
          raw,
          value: lower,
          start: index,
          end: index + raw.length,
        });
      } else if (resolveObjectType(lower)) {
        tokens.push({
          kind: "OBJECT",
          raw,
          value: resolveObjectType(lower)!,
          start: index,
          end: index + raw.length,
        });
      } else if (resolveActionType(lower)) {
        tokens.push({
          kind: "ACTION",
          raw,
          value: resolveActionType(lower)!,
          start: index,
          end: index + raw.length,
        });
      } else if (resolveDirection(lower)) {
        tokens.push({
          kind: "DIRECTION",
          raw,
          value: resolveDirection(lower)!,
          start: index,
          end: index + raw.length,
        });
      } else if (resolveSizeScale(lower) !== undefined) {
        tokens.push({
          kind: "SIZE",
          raw,
          value: lower,
          start: index,
          end: index + raw.length,
        });
      } else {
        tokens.push({
          kind: "WORD",
          raw,
          value: lower,
          start: index,
          end: index + raw.length,
        });
      }
      index += raw.length;
      continue;
    }

    // Advance past unrecognized character
    index += 1;
  }

  return tokens;
}

/**
 * Splits a token stream into ordered clauses at CLAUSE_SEP tokens.
 */
export function splitIntoClauses(tokens: Token[]): Token[][] {
  const clauses: Token[][] = [];
  let current: Token[] = [];

  for (const token of tokens) {
    if (token.kind === "CLAUSE_SEP") {
      if (current.length > 0) {
        clauses.push(current);
        current = [];
      }
    } else {
      current.push(token);
    }
  }

  if (current.length > 0) {
    clauses.push(current);
  }

  return clauses;
}
