/**
 * Deterministic client/API mirror of services/renderer/engine/analyzer/script_parser.py
 * for estimating scene count and reading-paced video duration before rendering.
 */

export const MAX_SCRIPT_SCENES = 40;
export const WORDS_PER_SECOND = 2.5; // ~150 WPM natural reading speed
export const MIN_SCENE_DURATION_SEC = 4;
export const MAX_SCENE_DURATION_SEC = 25;
export const PROSE_SPLIT_WORD_THRESHOLD = 45;
export const PROSE_SPLIT_SENTENCE_THRESHOLD = 3;
export const TARGET_WORDS_PER_PROSE_SCENE = 34;

export type PromptSplitMode =
  | "explicit_headers"
  | "list_items"
  | "paragraphs"
  | "sentences"
  | "single";

export type ScenePreviewEstimate = {
  title: string;
  wordCount: number;
  durationSec: number;
};

export type PromptPacingEstimate = {
  sceneCount: number;
  estimatedDurationSec: number;
  mode: PromptSplitMode;
  scenePreviews: ScenePreviewEstimate[];
};

const SCENE_HEADER_RE =
  /^\s*(?:#{0,3}\s*SCENE\s+(\d+)\s*[:\-–]\s*(.+?)|#{1,3}\s*(\d+)\s*[.):\-–]\s*(.+?))\s*$/gim;

const NUMBERED_STEP_HEADER_RE =
  /^\s*(?:(\d+)\s*[.)]\s*\*\*([^*:\n]{2,80}?)(?:\s*:)?\*\*\s*:?\s*|(?:step|part)\s+(\d+)\s*[:\-–]\s*([^\n]{2,80}?)\s*$)/gim;

const META_SECTION_HEADER_RE =
  /^\s*#{1,3}\s*(?:STRICT\s+VISUAL\s+GENERATION\s+RULES|VISUAL\s+GENERATION\s+RULES|VISUAL\s+REQUIREMENTS|VIDEO\s+REQUIREMENTS|FINAL\s+OUTPUT|IMPORTANT|OUTPUT)\b/im;

const TRAILING_META_LINE_RE =
  /^\s*(?:use\s+realistic|maintain\s+scientific|generate\s+a\s+complete|include\s+clear\s+educational)\b/i;

const DATA_KV_BULLET_RE =
  /^[-•*]\s+[A-Za-z][A-Za-z0-9 ]{0,22}\s*:\s*\d+(?:\.\d+)?(?:\s*(?:°C|°F|%|cm|m|kg|students?))?$/i;

const VOICEOVER_LINE_RE = /^\s*(?:voice[\s-]?over|narration)\s*:\s*(.*)$/i;

const SENTENCE_ABBREV_RE = /\b(?:e\.g|i\.e|vs|dr|mr|mrs|ms|prof|etc|fig|no|approx)\./gi;

function countWords(text: string): number {
  const matches = text.match(/\S+/g);
  return matches ? matches.length : 0;
}

export function estimateSceneDurationSec(text: string): number {
  const raw = countWords(text) / WORDS_PER_SECOND + 1.5;
  return Math.round(Math.max(MIN_SCENE_DURATION_SEC, Math.min(MAX_SCENE_DURATION_SEC, raw)) * 100) / 100;
}

export function splitIntoSentences(text: string): string[] {
  const clean = text.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
  if (!clean) return [];
  const sentinel = "\u0000";
  const protectedText = clean
    .replace(SENTENCE_ABBREV_RE, (m) => m.replace(/\./g, sentinel))
    .replace(/(?<=\d)\.(?=\d)/g, sentinel);
  return protectedText
    .split(/(?<=[.!?])\s+/)
    .map((p) => p.replaceAll(sentinel, ".").trim())
    .filter(Boolean);
}

function stripMetaSections(text: string): string {
  const match = META_SECTION_HEADER_RE.exec(text);
  if (match && match.index > 0) {
    return text.slice(0, match.index).trim();
  }
  return text;
}

function stripTrailingMetaLines(text: string): string {
  const lines = text.split("\n");
  while (lines.length > 0) {
    const last = lines[lines.length - 1]?.trim() ?? "";
    if (!last || TRAILING_META_LINE_RE.test(last)) {
      lines.pop();
      continue;
    }
    break;
  }
  return lines.join("\n").trim();
}

function extractCaptionAndBody(text: string): { caption: string; body: string } {
  const lines = text.split("\n");
  const captionParts: string[] = [];
  const kept: string[] = [];
  let capturing = false;

  for (const line of lines) {
    const m = VOICEOVER_LINE_RE.exec(line);
    if (m) {
      const rest = (m[1] ?? "").trim().replace(/^["“”']+|["“”']+$/g, "");
      if (rest) {
        captionParts.push(rest);
        capturing = false;
      } else {
        capturing = true;
      }
      continue;
    }
    if (capturing) {
      const s = line.trim();
      if (!s) {
        capturing = false;
        continue;
      }
      captionParts.push(s.replace(/^["“”']+|["“”']+$/g, ""));
      if (s.endsWith('"') || s.endsWith("”") || s.endsWith("'")) {
        capturing = false;
      }
      continue;
    }
    kept.push(line);
  }

  return {
    caption: captionParts.map((p) => p.trim()).filter(Boolean).join(" ").slice(0, 2000),
    body: kept.join("\n").trim(),
  };
}

function deriveBlockTitle(text: string, fallbackIdx: number): string {
  const firstLine = (text.split("\n")[0] ?? text)
    .replace(/^[#\-•*\d.)\s]+/, "")
    .trim()
    .replace(/^[*_]+|[*_]+$/g, "");
  const colonMatch = /^([^:]{3,42}):\s+\S/.exec(firstLine);
  if (colonMatch?.[1]) {
    return colonMatch[1].trim().slice(0, 64);
  }
  const firstSent = splitIntoSentences(firstLine)[0] ?? firstLine;
  const words = firstSent.split(/\s+/).filter(Boolean);
  if (words.length > 6) {
    return words.slice(0, 6).join(" ").replace(/[,;:.!?]+$/, "");
  }
  return firstSent.replace(/[,;:.!?]+$/, "") || `Scene ${fallbackIdx + 1}`;
}

function groupSentencesIntoBlocks(text: string): Array<{ title: string; body: string }> {
  const sentences = splitIntoSentences(text);
  if (sentences.length < 2) return [];

  const blocks: Array<{ title: string; body: string }> = [];
  let curSents: string[] = [];
  let curWords = 0;

  for (const sent of sentences) {
    const wc = countWords(sent);
    if (
      curSents.length > 0 &&
      ((curWords + wc > TARGET_WORDS_PER_PROSE_SCENE && curWords >= 12) || curSents.length >= 3)
    ) {
      const body = curSents.join(" ").trim();
      blocks.push({ title: deriveBlockTitle(body, blocks.length), body });
      curSents = [sent];
      curWords = wc;
    } else {
      curSents.push(sent);
      curWords += wc;
    }
  }

  if (curSents.length > 0) {
    const body = curSents.join(" ").trim();
    blocks.push({ title: deriveBlockTitle(body, blocks.length), body });
  }

  if (blocks.length >= 2) {
    const last = blocks[blocks.length - 1];
    const prev = blocks[blocks.length - 2];
    if (last && prev && countWords(last.body) < 8) {
      const merged = `${prev.body} ${last.body}`.trim();
      if (countWords(merged) <= TARGET_WORDS_PER_PROSE_SCENE + 18) {
        blocks[blocks.length - 2] = { title: prev.title, body: merged };
        blocks.pop();
      }
    }
  }

  return blocks;
}

function splitPlainListItems(text: string): Array<{ title: string; body: string }> {
  const lines = text.split("\n");
  const numItems: Array<{ lineIdx: number; head: string }> = [];
  for (let i = 0; i < lines.length; i += 1) {
    const m = /^\s*\d+\s*[.)]\s+(.+?)\s*$/.exec(lines[i] ?? "");
    if (m?.[1]) {
      numItems.push({ lineIdx: i, head: m[1].trim() });
    }
  }
  if (numItems.length >= 2) {
    return numItems.map((item, pos) => {
      const endIdx = numItems[pos + 1]?.lineIdx ?? lines.length;
      const cont = lines
        .slice(item.lineIdx + 1, endIdx)
        .map((l) => l.trim())
        .filter(Boolean)
        .join("\n");
      return {
        title: deriveBlockTitle(item.head, pos),
        body: cont ? `${item.head}\n${cont}`.trim() : item.head,
      };
    });
  }

  const bulletItems: Array<{ lineIdx: number; head: string }> = [];
  let kvCount = 0;
  for (let i = 0; i < lines.length; i += 1) {
    const s = (lines[i] ?? "").trim();
    if (/^[-•*]\s+.+/.test(s)) {
      if (DATA_KV_BULLET_RE.test(s)) kvCount += 1;
      bulletItems.push({ lineIdx: i, head: s.replace(/^[-•*]\s+/, "").trim() });
    }
  }
  if (bulletItems.length >= 2 && kvCount < bulletItems.length) {
    return bulletItems.map((item, pos) => {
      const endIdx = bulletItems[pos + 1]?.lineIdx ?? lines.length;
      const cont = lines
        .slice(item.lineIdx + 1, endIdx)
        .map((l) => l.trim())
        .filter(Boolean)
        .join("\n");
      return {
        title: deriveBlockTitle(item.head, pos),
        body: cont ? `${item.head}\n${cont}`.trim() : item.head,
      };
    });
  }

  return [];
}

function findHeaderMatches(text: string): RegExpExecArray[] {
  const explicit: RegExpExecArray[] = [];
  SCENE_HEADER_RE.lastIndex = 0;
  let m: RegExpExecArray | null = SCENE_HEADER_RE.exec(text);
  while (m !== null) {
    explicit.push(m);
    m = SCENE_HEADER_RE.exec(text);
  }
  if (explicit.length >= 2) return explicit;

  const steps: RegExpExecArray[] = [];
  NUMBERED_STEP_HEADER_RE.lastIndex = 0;
  m = NUMBERED_STEP_HEADER_RE.exec(text);
  while (m !== null) {
    steps.push(m);
    m = NUMBERED_STEP_HEADER_RE.exec(text);
  }
  return steps.length >= 2 ? steps : explicit;
}

export function estimatePromptPacing(prompt: string): PromptPacingEstimate {
  const normalized = stripMetaSections(prompt.replace(/\r\n/g, "\n").trim());
  if (!normalized) {
    return {
      sceneCount: 0,
      estimatedDurationSec: 0,
      mode: "single",
      scenePreviews: [],
    };
  }

  // Tier 1: Explicit headers / bold steps
  const headerMatches = findHeaderMatches(normalized);
  if (headerMatches.length >= 2) {
    const selected = headerMatches.slice(0, MAX_SCRIPT_SCENES);
    const previews: ScenePreviewEstimate[] = selected.map((m, idx) => {
      const rawTitle = m[2] ?? m[4] ?? `Scene ${idx + 1}`;
      const title = rawTitle.trim().replace(/[#*:]+$/, "").trim().slice(0, 96) || `Scene ${idx + 1}`;
      const start = m.index + m[0].length;
      const end = headerMatches[idx + 1]?.index ?? normalized.length;
      let rawBody = normalized.slice(start, end).trim();
      if (idx === selected.length - 1) {
        rawBody = stripTrailingMetaLines(rawBody);
      }
      const { caption, body } = extractCaptionAndBody(rawBody);
      const source = caption || body || title;
      return {
        title,
        wordCount: countWords(source),
        durationSec: estimateSceneDurationSec(source),
      };
    });
    const total = Math.round(previews.reduce((sum, s) => sum + s.durationSec, 0) * 10) / 10;
    return {
      sceneCount: previews.length,
      estimatedDurationSec: total,
      mode: "explicit_headers",
      scenePreviews: previews,
    };
  }

  const { caption: globalCaption, body: strippedBody } = extractCaptionAndBody(normalized);
  const cleanedBody = stripTrailingMetaLines(strippedBody);

  // Tier 2: Plain numbered / bullet list items
  const listBlocks = splitPlainListItems(cleanedBody);
  if (listBlocks.length >= 2) {
    const selected = listBlocks.slice(0, MAX_SCRIPT_SCENES);
    const previews: ScenePreviewEstimate[] = selected.map((b, idx) => {
      const source = idx === selected.length - 1 && globalCaption ? globalCaption : b.body || b.title;
      return {
        title: b.title,
        wordCount: countWords(source),
        durationSec: estimateSceneDurationSec(source),
      };
    });
    const total = Math.round(previews.reduce((sum, s) => sum + s.durationSec, 0) * 10) / 10;
    return {
      sceneCount: previews.length,
      estimatedDurationSec: total,
      mode: "list_items",
      scenePreviews: previews,
    };
  }

  // Tier 3 (blank-line paragraphs) and Tier 4 (grouped sentences for dense prose)
  const paras = cleanedBody
    .split(/\n\s*\n+/)
    .map((p) => p.trim())
    .filter((p) => p && !TRAILING_META_LINE_RE.test(p));

  if (paras.length >= 2) {
    const blocks: Array<{ title: string; body: string }> = [];
    for (const p of paras) {
      if (
        countWords(p) > PROSE_SPLIT_WORD_THRESHOLD ||
        splitIntoSentences(p).length > PROSE_SPLIT_SENTENCE_THRESHOLD
      ) {
        const sub = groupSentencesIntoBlocks(p);
        if (sub.length > 0) {
          blocks.push(...sub);
          continue;
        }
      }
      blocks.push({ title: deriveBlockTitle(p, blocks.length), body: p });
    }
    if (blocks.length >= 2) {
      const selected = blocks.slice(0, MAX_SCRIPT_SCENES);
      const previews: ScenePreviewEstimate[] = selected.map((b, idx) => {
        const source = idx === selected.length - 1 && globalCaption ? globalCaption : b.body || b.title;
        return {
          title: b.title,
          wordCount: countWords(source),
          durationSec: estimateSceneDurationSec(source),
        };
      });
      const total = Math.round(previews.reduce((sum, s) => sum + s.durationSec, 0) * 10) / 10;
      return {
        sceneCount: previews.length,
        estimatedDurationSec: total,
        mode: "paragraphs",
        scenePreviews: previews,
      };
    }
  }

  const singleBlock = paras[0] ?? cleanedBody;
  if (
    countWords(singleBlock) > PROSE_SPLIT_WORD_THRESHOLD ||
    splitIntoSentences(singleBlock).length > PROSE_SPLIT_SENTENCE_THRESHOLD
  ) {
    const grouped = groupSentencesIntoBlocks(singleBlock);
    if (grouped.length >= 2) {
      const selected = grouped.slice(0, MAX_SCRIPT_SCENES);
      const previews: ScenePreviewEstimate[] = selected.map((b, idx) => {
        const source = idx === selected.length - 1 && globalCaption ? globalCaption : b.body || b.title;
        return {
          title: b.title,
          wordCount: countWords(source),
          durationSec: estimateSceneDurationSec(source),
        };
      });
      const total = Math.round(previews.reduce((sum, s) => sum + s.durationSec, 0) * 10) / 10;
      return {
        sceneCount: previews.length,
        estimatedDurationSec: total,
        mode: "sentences",
        scenePreviews: previews,
      };
    }
  }

  const source = globalCaption || cleanedBody || normalized;
  const durationSec = estimateSceneDurationSec(source);
  return {
    sceneCount: 1,
    estimatedDurationSec: durationSec,
    mode: "single",
    scenePreviews: [
      {
        title: deriveBlockTitle(source, 0),
        wordCount: countWords(source),
        durationSec,
      },
    ],
  };
}
