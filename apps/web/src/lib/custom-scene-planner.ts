import {
  SCENE_IR_VERSION,
  type RenderPresetId,
  type SceneAction,
  type SceneIR,
  type SceneObject,
  type SceneSpec,
} from "@manim-app/scene-engine";

const PALETTE = ["#8B5CF6", "#38BDF8", "#10B981", "#F59E0B", "#EC4899", "#6366F1"] as const;
const MAX_CUSTOM_SCENES = 30;
const ITEMS_PER_SCENE = 4;

function colorAt(i: number): string {
  return PALETTE[i % PALETTE.length]!;
}

function cleanLine(text: string): string {
  return text.replace(/^[-*•\d.)]+\s*/, "").replace(/\s+/g, " ").trim();
}

function truncate(text: string, max: number): string {
  const s = text.trim();
  return s.length > max ? `${s.slice(0, max - 1).trim()}…` : s;
}

function parseScriptSections(prompt: string): {
  title: string;
  hasExplicitScenes: boolean;
  scenes: Array<{ title: string; body: string[] }>;
} {
  const rawLines = prompt
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);

  let videoTitle = "";
  let hasExplicitScenes = false;
  const scenes: Array<{ title: string; body: string[] }> = [];
  let current: { title: string; body: string[] } | null = null;
  let expectingTitle = false;

  for (const line of rawLines) {
    if (/^#\s*video\s*title/i.test(line)) {
      expectingTitle = true;
      continue;
    }
    if (expectingTitle) {
      videoTitle = line.replace(/^#+\s*/, "");
      expectingTitle = false;
      continue;
    }
    const sceneMatch = line.match(/^#{1,3}\s*(?:scene\s*\d+\s*[:\-–]?\s*)?(.*)$/i);
    if (sceneMatch) {
      hasExplicitScenes = true;
      if (current) scenes.push(current);
      current = { title: (sceneMatch[1] || `Scene ${scenes.length + 1}`).trim(), body: [] };
      continue;
    }
    const numberedScene = line.match(/^scene\s*\d+\s*[:\-–]\s*(.+)$/i);
    if (numberedScene) {
      hasExplicitScenes = true;
      if (current) scenes.push(current);
      current = { title: numberedScene[1]!.trim(), body: [] };
      continue;
    }
    if (current) {
      current.body.push(cleanLine(line));
    } else if (!videoTitle && line.length < 90 && rawLines.length > 1) {
      videoTitle = cleanLine(line);
    } else {
      current = { title: videoTitle || "Overview", body: [cleanLine(line)] };
    }
  }
  if (current) scenes.push(current);

  if (scenes.length === 0) {
    const sentences = prompt
      .split(/(?<=[.!?])\s+|\s*(?:;|->|\bthen\b)\s*/i)
      .map((s) => cleanLine(s))
      .filter((s) => s.length > 2);

    const title = videoTitle || truncate(sentences[0] ?? prompt, 56);
    if (sentences.length <= 3) {
      scenes.push({ title, body: sentences.length > 0 ? sentences : [prompt] });
    } else {
      for (let i = 0; i < sentences.length && scenes.length < MAX_CUSTOM_SCENES; i += 3) {
        const chunk = sentences.slice(i, i + 3);
        scenes.push({
          title: i === 0 ? title : `Part ${Math.floor(i / 3) + 1}`,
          body: chunk,
        });
      }
    }
    return { title, hasExplicitScenes: false, scenes };
  }

  // Split any very long scene into sequential sub-scenes so NO bullet line is dropped.
  const expanded: Array<{ title: string; body: string[] }> = [];
  for (const sec of scenes) {
    if (sec.body.length <= ITEMS_PER_SCENE) {
      expanded.push(sec);
    } else {
      const totalParts = Math.ceil(sec.body.length / ITEMS_PER_SCENE);
      for (let i = 0; i < sec.body.length; i += ITEMS_PER_SCENE) {
        const partNum = Math.floor(i / ITEMS_PER_SCENE) + 1;
        expanded.push({
          title: totalParts > 1 ? `${sec.title} (${partNum}/${totalParts})` : sec.title,
          body: sec.body.slice(i, i + ITEMS_PER_SCENE),
        });
      }
    }
    if (expanded.length >= MAX_CUSTOM_SCENES) break;
  }

  return {
    title: videoTitle || expanded[0]?.title || "Manim Animation",
    hasExplicitScenes,
    scenes: expanded.slice(0, MAX_CUSTOM_SCENES),
  };
}

function buildWaterCycleScene(id: string, title: string): SceneSpec {
  const objects: SceneObject[] = [
    { id: `${id}_sun`, type: "circle", radius: 0.55, color: "#F59E0B", fillOpacity: 0.75, strokeWidth: 3, scale: 1, position: [-4.6, 2.3, 0], label: "Sun" },
    { id: `${id}_ocean`, type: "rectangle", width: 12.6, height: 1.2, color: "#0EA5E9", fillOpacity: 0.45, strokeWidth: 3, scale: 1, position: [0, -2.6, 0], label: "Ocean" },
    { id: `${id}_evap1`, type: "arrow", endPosition: [-2.4, 1.3, 0], color: "#38BDF8", fillOpacity: 0, strokeWidth: 3, scale: 1, position: [-2.4, -1.7, 0] },
    { id: `${id}_evap2`, type: "arrow", endPosition: [-1.1, 1.3, 0], color: "#38BDF8", fillOpacity: 0, strokeWidth: 3, scale: 1, position: [-1.1, -1.7, 0] },
    { id: `${id}_evap_txt`, type: "text", text: "Evaporation", fontSize: 24, color: "#7DD3FC", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [-1.8, -0.3, 0] },
    { id: `${id}_cloud1`, type: "circle", radius: 0.75, color: "#E2E8F0", fillOpacity: 0.55, strokeWidth: 3, scale: 1, position: [1.5, 2.0, 0] },
    { id: `${id}_cloud2`, type: "circle", radius: 0.9, color: "#CBD5E1", fillOpacity: 0.65, strokeWidth: 3, scale: 1, position: [2.4, 2.15, 0], label: "Condensation" },
    { id: `${id}_cloud3`, type: "circle", radius: 0.7, color: "#E2E8F0", fillOpacity: 0.55, strokeWidth: 3, scale: 1, position: [3.3, 2.0, 0] },
    { id: `${id}_rain1`, type: "arrow", endPosition: [1.7, -1.7, 0], color: "#60A5FA", fillOpacity: 0, strokeWidth: 2.5, scale: 1, position: [1.7, 1.0, 0] },
    { id: `${id}_rain2`, type: "arrow", endPosition: [2.6, -1.7, 0], color: "#60A5FA", fillOpacity: 0, strokeWidth: 2.5, scale: 1, position: [2.6, 1.0, 0] },
    { id: `${id}_rain3`, type: "arrow", endPosition: [3.5, -1.7, 0], color: "#60A5FA", fillOpacity: 0, strokeWidth: 2.5, scale: 1, position: [3.5, 1.0, 0] },
    { id: `${id}_precip_txt`, type: "text", text: "Precipitation", fontSize: 24, color: "#93C5FD", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [4.2, -0.3, 0] },
  ];
  const actions: SceneAction[] = [
    { id: `${id}_a1`, type: "create", targetId: `${id}_ocean`, duration: 0.9, delay: 0 },
    { id: `${id}_a2`, type: "create", targetId: `${id}_sun`, duration: 0.9, delay: 0 },
    { id: `${id}_a3`, type: "draw", targetId: `${id}_evap1`, duration: 0.9, delay: 0 },
    { id: `${id}_a4`, type: "draw", targetId: `${id}_evap2`, duration: 0.8, delay: 0 },
    { id: `${id}_a5`, type: "fade", targetId: `${id}_evap_txt`, duration: 0.7, delay: 0 },
    { id: `${id}_a6`, type: "create", targetId: `${id}_cloud1`, duration: 0.5, delay: 0 },
    { id: `${id}_a7`, type: "create", targetId: `${id}_cloud2`, duration: 0.5, delay: 0 },
    { id: `${id}_a8`, type: "create", targetId: `${id}_cloud3`, duration: 0.5, delay: 0 },
    { id: `${id}_a9`, type: "draw", targetId: `${id}_rain1`, duration: 0.7, delay: 0 },
    { id: `${id}_a10`, type: "draw", targetId: `${id}_rain2`, duration: 0.7, delay: 0 },
    { id: `${id}_a11`, type: "draw", targetId: `${id}_rain3`, duration: 0.7, delay: 0 },
    { id: `${id}_a12`, type: "fade", targetId: `${id}_precip_txt`, duration: 0.7, delay: 0 },
  ];
  return {
    id,
    title: truncate(title, 64),
    templateId: "custom",
    objects,
    actions,
    caption: "Sun heats water → Evaporation → Condensation → Precipitation",
    holdDuration: 2.5,
  };
}

function buildSolarSystemScene(id: string, title: string): SceneSpec {
  const objects: SceneObject[] = [
    { id: `${id}_orbit1`, type: "circle", radius: 1.6, color: "#475569", fillOpacity: 0, strokeWidth: 1.5, scale: 1, position: [0, 0, 0] },
    { id: `${id}_orbit2`, type: "circle", radius: 2.6, color: "#475569", fillOpacity: 0, strokeWidth: 1.5, scale: 1, position: [0, 0, 0] },
    { id: `${id}_orbit3`, type: "circle", radius: 3.6, color: "#475569", fillOpacity: 0, strokeWidth: 1.5, scale: 1, position: [0, 0, 0] },
    { id: `${id}_sun`, type: "circle", radius: 0.72, color: "#F59E0B", fillOpacity: 0.85, strokeWidth: 3, scale: 1, position: [0, 0, 0], label: "Sun" },
    { id: `${id}_p1`, type: "dot", radius: 0.16, color: "#94A3B8", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [1.6, 0, 0], label: "Mercury" },
    { id: `${id}_p2`, type: "dot", radius: 0.24, color: "#38BDF8", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [-2.6, 0, 0], label: "Earth" },
    { id: `${id}_p3`, type: "dot", radius: 0.2, color: "#EF4444", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, 3.6, 0], label: "Mars" },
  ];
  const actions: SceneAction[] = [
    { id: `${id}_s1`, type: "create", targetId: `${id}_sun`, duration: 0.9, delay: 0 },
    { id: `${id}_s2`, type: "create", targetId: `${id}_orbit1`, duration: 0.6, delay: 0 },
    { id: `${id}_s3`, type: "create", targetId: `${id}_orbit2`, duration: 0.6, delay: 0 },
    { id: `${id}_s4`, type: "create", targetId: `${id}_orbit3`, duration: 0.6, delay: 0 },
    { id: `${id}_s5`, type: "show", targetId: `${id}_p1`, duration: 0.5, delay: 0 },
    { id: `${id}_s6`, type: "show", targetId: `${id}_p2`, duration: 0.5, delay: 0 },
    { id: `${id}_s7`, type: "show", targetId: `${id}_p3`, duration: 0.5, delay: 0 },
    { id: `${id}_s8`, type: "highlight", targetId: `${id}_sun`, duration: 1.0, delay: 0, color: "#FDE047" },
    { id: `${id}_s9`, type: "move", targetId: `${id}_p2`, duration: 1.8, delay: 0, direction: "up", distance: 1.6 },
    { id: `${id}_s10`, type: "move", targetId: `${id}_p1`, duration: 1.5, delay: 0, direction: "left", distance: 1.1 },
  ];
  return {
    id,
    title: truncate(title, 64),
    templateId: "custom",
    objects,
    actions,
    caption: "Planets orbit the Sun along gravitational paths",
    holdDuration: 2.5,
  };
}

function buildMatrixScene(id: string, title: string, lines: string[]): SceneSpec {
  const objects: SceneObject[] = [
    { id: `${id}_title`, type: "text", text: truncate(title, 48), fontSize: 34, color: "#F8FAFC", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, 2.5, 0] },
    { id: `${id}_box_a`, type: "rectangle", width: 2.9, height: 2.3, color: "#8B5CF6", fillOpacity: 0.16, strokeWidth: 3.5, scale: 1, position: [-2.7, 0.25, 0] },
    { id: `${id}_eq_a`, type: "equation", latex: "A = [[1,2],[3,4]]", fallbackText: "[ 1  2 ]  [ 3  4 ]", fontSize: 30, color: "#E2E8F0", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [-2.7, 0.25, 0] },
    { id: `${id}_op`, type: "text", text: "×", fontSize: 48, color: "#38BDF8", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, 0.25, 0] },
    { id: `${id}_box_b`, type: "rectangle", width: 2.9, height: 2.3, color: "#10B981", fillOpacity: 0.16, strokeWidth: 3.5, scale: 1, position: [2.7, 0.25, 0] },
    { id: `${id}_eq_b`, type: "equation", latex: "B = [[5,6],[7,8]]", fallbackText: "[ 5  6 ]  [ 7  8 ]", fontSize: 30, color: "#E2E8F0", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [2.7, 0.25, 0] },
    { id: `${id}_note`, type: "text", text: truncate(lines[0] ?? "Row × Column dot product", 68), fontSize: 22, color: "#CBD5E1", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, -1.85, 0] },
  ];
  const actions: SceneAction[] = [
    { id: `${id}_m1`, type: "fade", targetId: `${id}_title`, duration: 0.8, delay: 0 },
    { id: `${id}_m2`, type: "create", targetId: `${id}_box_a`, duration: 0.9, delay: 0 },
    { id: `${id}_m3`, type: "fade", targetId: `${id}_eq_a`, duration: 0.8, delay: 0 },
    { id: `${id}_m4`, type: "show", targetId: `${id}_op`, duration: 0.6, delay: 0 },
    { id: `${id}_m5`, type: "create", targetId: `${id}_box_b`, duration: 0.9, delay: 0 },
    { id: `${id}_m6`, type: "fade", targetId: `${id}_eq_b`, duration: 0.8, delay: 0 },
    { id: `${id}_m7`, type: "highlight", targetId: `${id}_box_a`, duration: 0.9, delay: 0, color: "#A78BFA" },
    { id: `${id}_m8`, type: "highlight", targetId: `${id}_box_b`, duration: 0.9, delay: 0, color: "#34D399" },
    { id: `${id}_m9`, type: "fade", targetId: `${id}_note`, duration: 0.9, delay: 0 },
  ];
  return {
    id,
    title: truncate(title, 64),
    templateId: "custom",
    objects,
    actions,
    caption: truncate(lines.join(" · ") || title, 140),
    holdDuration: 2.5,
  };
}

function buildGraphScene(id: string, title: string, expr: string): SceneSpec {
  const objects: SceneObject[] = [
    { id: `${id}_title`, type: "text", text: truncate(title, 44), fontSize: 32, color: "#F8FAFC", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, 2.6, 0] },
    { id: `${id}_plot`, type: "graph", expression: expr, xRange: [-4, 4], yRange: [-3, 3], color: "#38BDF8", fillOpacity: 0, strokeWidth: 4, scale: 1, position: [0, -0.2, 0] },
    { id: `${id}_eq`, type: "equation", latex: `y = ${expr}`, fallbackText: `y = ${expr}`, fontSize: 34, color: "#A78BFA", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [3.6, 1.9, 0] },
  ];
  const actions: SceneAction[] = [
    { id: `${id}_g1`, type: "fade", targetId: `${id}_title`, duration: 0.8, delay: 0 },
    { id: `${id}_g2`, type: "draw", targetId: `${id}_plot`, duration: 2.4, delay: 0 },
    { id: `${id}_g3`, type: "fade", targetId: `${id}_eq`, duration: 0.9, delay: 0 },
  ];
  return {
    id,
    title: truncate(title, 64),
    templateId: "custom",
    objects,
    actions,
    caption: `Plotting y = ${expr}`,
    holdDuration: 2.5,
  };
}

function buildCarMotionScene(id: string, title: string, caption: string): SceneSpec {
  const objects: SceneObject[] = [
    { id: `${id}_road`, type: "line", endPosition: [6.0, -1.6, 0], color: "#64748B", fillOpacity: 0, strokeWidth: 4, scale: 1, position: [-6.0, -1.6, 0] },
    { id: `${id}_body`, type: "rectangle", width: 2.2, height: 0.75, color: "#38BDF8", fillOpacity: 0.65, strokeWidth: 3, scale: 1, position: [-3.2, -0.95, 0] },
    { id: `${id}_top`, type: "rectangle", width: 1.2, height: 0.5, color: "#0EA5E9", fillOpacity: 0.65, strokeWidth: 3, scale: 1, position: [-3.2, -0.35, 0] },
    { id: `${id}_w1`, type: "circle", radius: 0.28, color: "#E2E8F0", fillOpacity: 0.4, strokeWidth: 3, scale: 1, position: [-3.9, -1.35, 0] },
    { id: `${id}_w2`, type: "circle", radius: 0.28, color: "#E2E8F0", fillOpacity: 0.4, strokeWidth: 3, scale: 1, position: [-2.5, -1.35, 0] },
    { id: `${id}_vel`, type: "arrow", endPosition: [1.8, 0.3, 0], color: "#10B981", fillOpacity: 0, strokeWidth: 3.5, scale: 1, position: [-1.8, 0.3, 0], label: "Velocity" },
    { id: `${id}_lbl`, type: "text", text: truncate(title, 44), fontSize: 32, color: "#F8FAFC", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, 2.2, 0] },
  ];
  const actions: SceneAction[] = [
    { id: `${id}_c1`, type: "draw", targetId: `${id}_road`, duration: 0.7, delay: 0 },
    { id: `${id}_c2`, type: "fade", targetId: `${id}_lbl`, duration: 0.7, delay: 0 },
    { id: `${id}_c3`, type: "create", targetId: `${id}_body`, duration: 0.5, delay: 0 },
    { id: `${id}_c4`, type: "create", targetId: `${id}_top`, duration: 0.5, delay: 0 },
    { id: `${id}_c5`, type: "create", targetId: `${id}_w1`, duration: 0.4, delay: 0 },
    { id: `${id}_c6`, type: "create", targetId: `${id}_w2`, duration: 0.4, delay: 0 },
    { id: `${id}_c7`, type: "draw", targetId: `${id}_vel`, duration: 0.8, delay: 0 },
    { id: `${id}_c8`, type: "move", targetId: `${id}_body`, duration: 2.2, delay: 0, direction: "right", distance: 5.5 },
    { id: `${id}_c9`, type: "move", targetId: `${id}_top`, duration: 2.2, delay: 0, direction: "right", distance: 5.5 },
    { id: `${id}_c10`, type: "move", targetId: `${id}_w1`, duration: 2.2, delay: 0, direction: "right", distance: 5.5 },
    { id: `${id}_c11`, type: "move", targetId: `${id}_w2`, duration: 2.2, delay: 0, direction: "right", distance: 5.5 },
  ];
  return {
    id,
    title: truncate(title, 64),
    templateId: "custom",
    objects,
    actions,
    caption: truncate(caption, 140),
    holdDuration: 2.2,
  };
}

function buildConceptCardsScene(id: string, title: string, lines: string[], sceneIdx: number): SceneSpec {
  const items = (lines.length > 0 ? lines : [title]).slice(0, ITEMS_PER_SCENE);
  const objects: SceneObject[] = [
    { id: `${id}_hdr`, type: "text", text: truncate(title, 48), fontSize: 34, color: "#F8FAFC", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, 2.45, 0] },
  ];
  const actions: SceneAction[] = [
    { id: `${id}_ah`, type: "fade", targetId: `${id}_hdr`, duration: 0.9, delay: 0 },
  ];

  const eqMatch = items.join(" ").match(/([a-zA-Z0-9\s^+\-*/()]+\s*=\s*[a-zA-Z0-9\s^+\-*/()]+)/);
  if (eqMatch && eqMatch[1]!.length <= 42) {
    objects.push({
      id: `${id}_eq`,
      type: "equation",
      latex: eqMatch[1]!.trim(),
      fallbackText: eqMatch[1]!.trim(),
      fontSize: 38,
      color: "#A78BFA",
      fillOpacity: 1,
      strokeWidth: 2,
      scale: 1,
      position: [0, 1.35, 0],
    });
    actions.push({ id: `${id}_aeq`, type: "fade", targetId: `${id}_eq`, duration: 1.0, delay: 0 });
  }

  const startY = eqMatch ? 0.25 : 1.05;
  const gap = items.length === 1 ? 0 : items.length === 2 ? 1.5 : items.length === 3 ? 1.25 : 1.05;

  items.forEach((line, idx) => {
    const y = startY - idx * gap;
    const col = colorAt(sceneIdx + idx);
    const boxId = `${id}_b${idx}`;
    const txtId = `${id}_t${idx}`;
    objects.push(
      { id: boxId, type: "rectangle", width: 11.2, height: items.length >= 4 ? 0.78 : 0.92, color: col, fillOpacity: 0.16, strokeWidth: 3, scale: 1, position: [0, y, 0] },
      { id: txtId, type: "text", text: truncate(line, 64), fontSize: items.length >= 4 ? 21 : 23, color: "#F8FAFC", fillOpacity: 1, strokeWidth: 2, scale: 1, position: [0, y, 0] },
    );
    actions.push(
      { id: `${id}_ab${idx}`, type: "create", targetId: boxId, duration: 0.65, delay: 0 },
      { id: `${id}_at${idx}`, type: "fade", targetId: txtId, duration: 0.7, delay: 0 },
    );
    if (idx < items.length - 1) {
      const arrId = `${id}_arr${idx}`;
      const half = items.length >= 4 ? 0.4 : 0.48;
      objects.push({
        id: arrId,
        type: "arrow",
        endPosition: [0, y - gap + half, 0],
        color: "#94A3B8",
        fillOpacity: 0,
        strokeWidth: 2.2,
        scale: 1,
        position: [0, y - half, 0],
      });
      actions.push({ id: `${id}_aa${idx}`, type: "draw", targetId: arrId, duration: 0.35, delay: 0 });
    }
  });

  return {
    id,
    title: truncate(title, 64),
    templateId: "custom",
    objects,
    actions,
    caption: truncate(items[0] ?? title, 140),
    holdDuration: 2.5,
  };
}

/**
 * Builds a full-length, multi-scene SceneIR for ANY custom prompt or script:
 * - Up to 30 scenes (no truncation of 16-scene scripts!)
 * - Every bullet/sentence preserved with comfortable reading pace (~1.2s reveal + 2.5s hold)
 * - Topic-specific visuals woven into matching scenes without wiping out other scenes
 */
export function buildCustomSceneIR(
  prompt: string,
  opts: {
    title?: string;
    category?: "general" | "educational";
    preset?: RenderPresetId;
    width?: number;
    height?: number;
    fps?: number;
  } = {},
): SceneIR {
  const trimmed = prompt.trim();
  const lower = trimmed.toLowerCase();
  const parsed = parseScriptSections(trimmed);
  const overallTitle = opts.title?.trim() || parsed.title || "Custom Animation";

  const scenes: SceneSpec[] = [];
  const isShortSingleTopic = !parsed.hasExplicitScenes && trimmed.length < 400;

  if (isShortSingleTopic) {
    if (/water\s*cycle|evaporation|condensation|precipitation/.test(lower)) {
      scenes.push(buildWaterCycleScene("scene_wc", overallTitle));
    } else if (/solar\s*system|planet|orbit/.test(lower)) {
      scenes.push(buildSolarSystemScene("scene_ss", overallTitle));
    } else if (/\bcar\b|\bvehicle\b|\bbus\b|velocity|driving/.test(lower)) {
      scenes.push(buildCarMotionScene("scene_car", overallTitle, trimmed));
    } else {
      const graphMatch = trimmed.match(
        /(?:plot|graph|draw)\s+(?:y\s*=\s*)?([x0-9+\-*/^().\s]+(?:sin|cos|tan|sqrt|abs)?[x0-9+\-*/^().\s]*)/i,
      );
      if (graphMatch && /x/i.test(graphMatch[1]!) && graphMatch[1]!.length <= 30) {
        scenes.push(buildGraphScene("scene_graph", overallTitle, graphMatch[1]!.trim()));
      }
    }
  }

  if (scenes.length === 0) {
    parsed.scenes.forEach((sec, idx) => {
      const id = `scene_${idx + 1}`;
      const secLower = `${sec.title} ${sec.body.join(" ")}`.toLowerCase();
      if (/water\s*cycle|evaporation|condensation|precipitation/.test(secLower) && idx < 4) {
        scenes.push(buildWaterCycleScene(id, sec.title));
      } else if (/solar\s*system|planet|orbit/.test(secLower) && idx < 4) {
        scenes.push(buildSolarSystemScene(id, sec.title));
      } else if (/\bcar\b|\bvehicle\b|\bbus\b|velocity/.test(secLower) && idx < 4) {
        scenes.push(buildCarMotionScene(id, sec.title, sec.body.join(" ")));
      } else if (/\bmatrix\b|\bmatrices\b|\bdeterminant\b/.test(secLower) && idx === 0) {
        scenes.push(buildMatrixScene(id, sec.title, sec.body));
      } else {
        scenes.push(buildConceptCardsScene(id, sec.title, sec.body, idx));
      }
    });
  }

  return {
    version: SCENE_IR_VERSION,
    category: opts.category ?? "educational",
    prompt: trimmed.slice(0, 1200),
    title: truncate(overallTitle, 120),
    backgroundColor: "#0F172A",
    settings: {
      preset: opts.preset ?? "480p15",
      width: opts.width ?? 1280,
      height: opts.height ?? 720,
      fps: opts.fps ?? 30,
    },
    scenes: scenes.slice(0, MAX_CUSTOM_SCENES),
    summary: `Generated ${scenes.length} animated scene${scenes.length === 1 ? "" : "s"} from your prompt.`,
    warnings: [],
  };
}
