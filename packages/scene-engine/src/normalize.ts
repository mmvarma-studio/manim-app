export type NormalizedText = {
  original: string;
  normalized: string;
  lowercase: string;
  quotedStrings: string[];
};

/**
 * Deterministic text normalizer that preserves math operators and quoted literals
 * while standardizing Unicode punctuation and whitespace.
 */
export function normalizeText(input: string): NormalizedText {
  const original = input.trim();
  const quotedStrings: string[] = [];

  // Normalize Unicode NFC and typographic characters
  let working = original
    .normalize("NFC")
    .replace(/[\u201C\u201D]/g, '"')
    .replace(/[\u2018\u2019]/g, "'")
    .replace(/[\u2212\u2013\u2014]/g, "-")
    .replace(/\u00D7/g, "*")
    .replace(/\u00F7/g, "/")
    .replace(/\u00B2/g, "^2")
    .replace(/\u00B3/g, "^3")
    .replace(/\u03C0/g, "pi")
    .replace(/\u03B8/g, "theta");

  // Collapse repeated whitespace
  working = working.replace(/\s+/g, " ").trim();

  // Extract double-quoted literals for exact preservation
  const quoteRegex = /"([^"]{1,120})"/g;
  let match: RegExpExecArray | null = quoteRegex.exec(working);
  while (match !== null) {
    const captured = match[1]?.trim();
    if (captured) {
      quotedStrings.push(captured);
    }
    match = quoteRegex.exec(working);
  }

  return {
    original,
    normalized: working,
    lowercase: working.toLowerCase(),
    quotedStrings,
  };
}
