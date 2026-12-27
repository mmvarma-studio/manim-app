import type { VisualFlow, VisualObj, VisualScene, VisualStory } from "./types";

const MAX_SCENES = 30;
const PALETTE = ["#38BDF8", "#8B5CF6", "#10B981", "#F59E0B", "#EC4899", "#6366F1"] as const;

function truncate(text: string, max: number): string {
  const s = text.replace(/\s+/g, " ").trim();
  return s.length > max ? `${s.slice(0, max - 1).trim()}…` : s;
}

function shortLabel(text: string, maxWords = 3): string {
  const cleaned = text
    .replace(/^[-*•\d.)#:]+\s*/, "")
    .replace(/[^\w\s×÷+\-=²³/^().]/g, "")
    .trim();
  const words = cleaned.split(/\s+/).filter(Boolean).slice(0, maxWords);
  return truncate(words.join(" "), 20);
}

function extractNumbers(text: string): number[] {
  return (text.match(/\d+/g) ?? []).map((n) => Number.parseInt(n, 10)).filter((n) => Number.isFinite(n));
}

function buildAdditionScene(id: string, title: string, a: number, b: number): VisualScene {
  const ca = Math.max(1, Math.min(5, a));
  const cb = Math.max(1, Math.min(5, b));
  const total = ca + cb;
  const objects: VisualObj[] = [];

  for (let i = 0; i < ca; i++) {
    objects.push({
      id: `${id}_l${i}`,
      kind: "apple",
      x: -5.0 + (i % 3) * 0.95,
      y: 1.15 - Math.floor(i / 3) * 1.0,
      scale: 0.95,
      appearAt: 0.2 + i * 0.22,
      motion: "slide_to",
      motionStart: 2.2,
      motionDuration: 1.1,
      toX: -1.6 + (i % 5) * 0.65,
      toY: -0.6,
    });
  }
  objects.push({
    id: `${id}_plus`,
    kind: "equation",
    x: -1.0,
    y: 0.85,
    text: "+",
    color: "#38BDF8",
    scale: 1.6,
    appearAt: 0.6 + ca * 0.2,
  });
  for (let i = 0; i < cb; i++) {
    objects.push({
      id: `${id}_r${i}`,
      kind: "apple",
      x: 1.2 + (i % 3) * 0.95,
      y: 1.15 - Math.floor(i / 3) * 1.0,
      scale: 0.95,
      color: "#F97316",
      appearAt: 0.9 + ca * 0.2 + i * 0.22,
      motion: "slide_to",
      motionStart: 2.5,
      motionDuration: 1.1,
      toX: -1.6 + ((ca + i) % 5) * 0.65,
      toY: -0.6 + Math.floor((ca + i) / 5) * 0.72,
    });
  }
  objects.push(
    {
      id: `${id}_basket`,
      kind: "basket",
      x: 0,
      y: -1.15,
      scale: 2.2,
      color: "#D97706",
      label: `${total} Total`,
      appearAt: 1.6,
      glowAt: 3.6,
      accentColor: "#FDE047",
    },
    {
      id: `${id}_eq`,
      kind: "badge",
      x: 0,
      y: 2.25,
      scale: 1.35,
      color: "#10B981",
      text: `${ca} + ${cb} = ${total}`,
      appearAt: 3.6,
      glowAt: 3.6,
    },
  );
  return {
    id,
    title: truncate(title, 48),
    subtitle: `Combine ${ca} apples and ${cb} apples to get ${total} in the basket.`,
    duration: 6.4,
    objects,
    flows: [],
  };
}

function buildSubtractionScene(id: string, title: string, a: number, b: number): VisualScene {
  const start = Math.max(3, Math.min(8, a));
  const take = Math.max(1, Math.min(start - 1, b));
  const rem = start - take;
  const objects: VisualObj[] = [];
  for (let i = 0; i < start; i++) {
    const isRemoved = i >= rem;
    objects.push({
      id: `${id}_b${i}`,
      kind: "ball",
      x: -((start - 1) * 0.65) + i * 1.3,
      y: 0.4,
      scale: 0.95,
      color: isRemoved ? "#EF4444" : "#38BDF8",
      appearAt: 0.2 + i * 0.14,
      motion: isRemoved ? "move_down" : "bounce",
      motionStart: isRemoved ? 2.2 : 3.6,
      motionDuration: 1.1,
      motionDist: 2.1,
    });
  }
  objects.push({
    id: `${id}_eq`,
    kind: "badge",
    x: 0,
    y: 2.15,
    scale: 1.35,
    color: "#38BDF8",
    text: `${start} − ${take} = ${rem}`,
    appearAt: 3.5,
    glowAt: 3.5,
  });
  return {
    id,
    title: truncate(title, 48),
    subtitle: `Start with ${start} balls, remove ${take}, and ${rem} remain.`,
    duration: 6.0,
    objects,
    flows: [],
  };
}

function buildMultiplicationScene(id: string, title: string, a: number, b: number): VisualScene {
  const groups = Math.max(2, Math.min(4, a));
  const each = Math.max(2, Math.min(4, b));
  const objects: VisualObj[] = [];
  const span = (groups - 1) * 3.1;
  for (let g = 0; g < groups; g++) {
    const gx = -span / 2 + g * 3.1;
    objects.push({
      id: `${id}_bsk${g}`,
      kind: "basket",
      x: gx,
      y: -0.9,
      scale: 1.25,
      label: `Group ${g + 1}`,
      appearAt: 0.2 + g * 0.35,
    });
    for (let k = 0; k < each; k++) {
      objects.push({
        id: `${id}_ap${g}_${k}`,
        kind: "apple",
        x: gx - ((each - 1) * 0.34) + k * 0.68,
        y: 0.1 + (k % 2) * 0.48,
        scale: 0.78,
        appearAt: 0.8 + g * 0.4 + k * 0.12,
        glowAt: 3.4,
        accentColor: "#FACC15",
      });
    }
  }
  objects.push({
    id: `${id}_eq`,
    kind: "badge",
    x: 0,
    y: 2.25,
    scale: 1.4,
    color: "#8B5CF6",
    text: `${groups} × ${each} = ${groups * each}`,
    appearAt: 3.4,
    glowAt: 3.4,
  });
  return {
    id,
    title: truncate(title, 48),
    subtitle: `${groups} baskets with ${each} apples each make ${groups * each} apples.`,
    duration: 6.2,
    objects,
    flows: [],
  };
}

function buildDivisionScene(id: string, title: string, total: number, people: number): VisualScene {
  const n = Math.max(2, Math.min(4, people));
  const items = Math.max(n, Math.min(12, total));
  const per = Math.floor(items / n);
  const objects: VisualObj[] = [
    {
      id: `${id}_choco`,
      kind: "chocolate",
      x: 0,
      y: 1.85,
      rows: 2,
      cols: Math.min(6, Math.ceil(items / 2)),
      scale: 0.95,
      label: `${items} Pieces`,
      appearAt: 0.2,
    },
  ];
  const flows: VisualFlow[] = [];
  const span = (n - 1) * 3.1;
  for (let i = 0; i < n; i++) {
    const px = -span / 2 + i * 3.1;
    objects.push({
      id: `${id}_h${i}`,
      kind: "human",
      x: px,
      y: -1.15,
      scale: 1.15,
      label: `${per} Each`,
      appearAt: 0.7 + i * 0.2,
      glowAt: 2.8,
      accentColor: "#10B981",
    });
    flows.push({
      id: `${id}_f${i}`,
      from: [0, 1.0],
      to: [px, 0.05],
      color: "#F59E0B",
      appearAt: 1.5 + i * 0.2,
      duration: 0.6,
      particles: true,
    });
  }
  return {
    id,
    title: truncate(title, 48),
    subtitle: `Share ${items} pieces equally among ${n} people: ${per} each.`,
    duration: 6.2,
    objects,
    flows,
  };
}

function buildFractionsScene(id: string, title: string, num: number, den: number): VisualScene {
  const total = Math.max(2, Math.min(8, den || 4));
  const pick = Math.max(1, Math.min(total, num || 1));
  return {
    id,
    title: truncate(title, 48),
    subtitle: `Taking ${pick} out of ${total} equal pizza slices represents ${pick}/${total}.`,
    duration: 6.0,
    objects: [
      {
        id: `${id}_pz`,
        kind: "pizza",
        x: -1.4,
        y: 0.05,
        scale: 2.1,
        value: pick,
        total,
        label: `${pick} / ${total} Slices`,
        appearAt: 0.2,
        glowAt: 2.2,
        accentColor: "#FACC15",
      },
      {
        id: `${id}_eq`,
        kind: "equation",
        x: 3.1,
        y: 0.2,
        scale: 2.2,
        color: "#FDE047",
        text: `${pick} / ${total}`,
        appearAt: 1.6,
        glowAt: 2.4,
      },
    ],
    flows: [
      {
        id: `${id}_f1`,
        from: [0.8, 0.2],
        to: [2.1, 0.2],
        color: "#F59E0B",
        appearAt: 1.2,
        duration: 0.6,
        particles: true,
      },
    ],
  };
}

function buildWaterCycleScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Sun heats water → Evaporation → Cloud Condensation → Falling Rain.",
    duration: 7.4,
    objects: [
      { id: `${id}_sun`, kind: "sun", x: -4.6, y: 2.2, scale: 1.15, label: "Sun", appearAt: 0.2 },
      { id: `${id}_ocean`, kind: "ocean", x: 0, y: -2.4, scale: 1.0, label: "Ocean", appearAt: 0.2 },
      { id: `${id}_cloud1`, kind: "cloud", x: 2.4, y: 2.1, scale: 1.45, label: "Condensation", appearAt: 2.0 },
      { id: `${id}_rain`, kind: "rain", x: 2.4, y: 0.4, scale: 1.6, label: "Rain", appearAt: 3.2 },
      { id: `${id}_tree`, kind: "tree", x: 4.9, y: -1.1, scale: 1.15, label: "Land", appearAt: 0.6 },
    ],
    flows: [
      { id: `${id}_evap1`, from: [-2.8, -1.6], to: [-1.2, 1.5], color: "#38BDF8", label: "Evaporation", appearAt: 1.0, duration: 1.0, particles: true, curved: -0.6 },
      { id: `${id}_wind`, from: [-0.8, 2.0], to: [1.0, 2.1], color: "#CBD5E1", appearAt: 1.8, duration: 0.8, dashed: true, particles: true },
      { id: `${id}_runoff`, from: [3.8, -1.8], to: [1.1, -1.9], color: "#60A5FA", label: "Runoff", appearAt: 4.1, duration: 0.8, particles: true },
    ],
  };
}

function buildSolarSystemScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Gravity keeps planets continuously orbiting around the Sun.",
    duration: 8.0,
    objects: [
      { id: `${id}_o1`, kind: "circle", x: 0, y: 0, scale: 2.2, color: "#475569", appearAt: 0.2 },
      { id: `${id}_o2`, kind: "circle", x: 0, y: 0, scale: 3.6, color: "#475569", appearAt: 0.3 },
      { id: `${id}_o3`, kind: "circle", x: 0, y: 0, scale: 5.0, color: "#475569", appearAt: 0.4 },
      { id: `${id}_sun`, kind: "sun", x: 0, y: 0, scale: 1.25, label: "Sun", appearAt: 0.2 },
      { id: `${id}_p1`, kind: "planet", x: 1.6, y: 0, scale: 0.55, color: "#94A3B8", label: "Mercury", appearAt: 0.6, motion: "orbit", orbitRadius: 1.6, orbitSpeed: 1.6, orbitPhase: 0.2 },
      { id: `${id}_p2`, kind: "planet", x: -2.6, y: 0, scale: 0.78, color: "#38BDF8", label: "Earth", appearAt: 0.8, motion: "orbit", orbitRadius: 2.6, orbitSpeed: 1.0, orbitPhase: 2.1 },
      { id: `${id}_p3`, kind: "planet", x: 3.6, y: 0, scale: 0.82, color: "#F59E0B", ring: true, label: "Saturn", appearAt: 1.0, motion: "orbit", orbitRadius: 3.6, orbitSpeed: 0.65, orbitPhase: 4.3 },
    ],
    flows: [],
  };
}

function buildPhotosynthesisScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Trees combine sunlight, CO₂, and water to release fresh oxygen.",
    duration: 7.0,
    objects: [
      { id: `${id}_sun`, kind: "sun", x: -4.4, y: 2.0, scale: 1.15, label: "Sunlight", appearAt: 0.2 },
      { id: `${id}_tree`, kind: "tree", x: 0.2, y: -0.35, scale: 2.35, label: "Plant", appearAt: 0.4, glowAt: 2.8, accentColor: "#22C55E" },
      { id: `${id}_co2`, kind: "molecule", moleculeKind: "co2", x: -4.1, y: -0.8, scale: 0.95, label: "CO₂", appearAt: 1.0 },
      { id: `${id}_h2o`, kind: "molecule", moleculeKind: "h2o", x: 0.2, y: -2.3, scale: 0.85, label: "Water", appearAt: 1.4 },
      { id: `${id}_o2`, kind: "molecule", moleculeKind: "o2", x: 4.3, y: 0.6, scale: 1.05, label: "Oxygen (O₂)", appearAt: 2.6, glowAt: 3.0, accentColor: "#38BDF8" },
    ],
    flows: [
      { id: `${id}_fl1`, from: [-3.4, 1.4], to: [-1.1, 0.3], color: "#FACC15", label: "Light", appearAt: 0.9, particles: true },
      { id: `${id}_fl2`, from: [-3.1, -0.7], to: [-1.2, -0.3], color: "#94A3B8", appearAt: 1.6, particles: true },
      { id: `${id}_fl3`, from: [0.2, -1.7], to: [0.2, -0.8], color: "#38BDF8", appearAt: 1.9, particles: true },
      { id: `${id}_fl4`, from: [1.5, 0.2], to: [3.4, 0.5], color: "#22C55E", label: "O₂", appearAt: 2.5, particles: true },
    ],
  };
}

function buildElectricityScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Electrons flow from the battery through the circuit to light the bulb.",
    duration: 6.8,
    objects: [
      { id: `${id}_bat`, kind: "battery", x: -3.5, y: 0, scale: 1.5, label: "Battery", appearAt: 0.2 },
      { id: `${id}_bulb`, kind: "bulb", x: 3.5, y: 0.1, scale: 1.55, powerOn: true, label: "Glowing Bulb", appearAt: 0.5, glowAt: 2.0 },
    ],
    flows: [
      { id: `${id}_top`, from: [-3.2, 1.2], to: [3.2, 1.2], color: "#FACC15", label: "Electron Flow", appearAt: 0.9, duration: 0.9, particles: true },
      { id: `${id}_bot`, from: [3.2, -1.1], to: [-3.2, -1.1], color: "#38BDF8", label: "Return Path", appearAt: 1.5, duration: 0.9, particles: true },
    ],
  };
}

function buildComputerScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Input flows into the CPU, which processes data and updates the screen.",
    duration: 6.6,
    objects: [
      { id: `${id}_kb`, kind: "keyboard", x: -4.2, y: 0, scale: 1.25, label: "Input", appearAt: 0.2 },
      { id: `${id}_cpu`, kind: "cpu", x: 0, y: 0, scale: 1.45, color: "#8B5CF6", label: "CPU", appearAt: 0.7, glowAt: 1.8 },
      { id: `${id}_mon`, kind: "monitor", x: 4.2, y: 0, scale: 1.3, color: "#38BDF8", label: "Output", appearAt: 1.2, glowAt: 2.6 },
    ],
    flows: [
      { id: `${id}_d1`, from: [-2.9, 0], to: [-1.1, 0], color: "#8B5CF6", label: "Data", appearAt: 1.3, particles: true },
      { id: `${id}_d2`, from: [1.1, 0], to: [2.9, 0], color: "#38BDF8", label: "Result", appearAt: 2.2, particles: true },
    ],
  };
}

function buildCarMotionScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Spinning wheels push the car forward along the road with constant velocity.",
    duration: 6.6,
    objects: [
      { id: `${id}_road`, kind: "road", x: 0, y: -1.45, scale: 1, appearAt: 0.2 },
      { id: `${id}_house`, kind: "house", x: -4.8, y: -0.3, scale: 0.9, label: "Start", appearAt: 0.3 },
      { id: `${id}_tree`, kind: "tree", x: 4.9, y: -0.3, scale: 0.95, label: "Goal", appearAt: 0.4 },
      {
        id: `${id}_car`,
        kind: "car",
        x: -3.6,
        y: -0.78,
        scale: 1.35,
        color: "#3B82F6",
        label: "Car",
        appearAt: 0.5,
        motion: "move_right",
        motionStart: 1.1,
        motionDuration: 4.2,
        motionDist: 6.8,
      },
      {
        id: `${id}_spd`,
        kind: "badge",
        x: 0,
        y: 2.1,
        scale: 1.25,
        color: "#10B981",
        text: "v = d / t",
        appearAt: 1.0,
        glowAt: 1.8,
      },
    ],
    flows: [
      { id: `${id}_vel`, from: [-2.0, 0.9], to: [2.4, 0.9], color: "#10B981", label: "Velocity", appearAt: 1.1, duration: 1.2, particles: true },
    ],
  };
}

function buildGravityScene(id: string, title: string): VisualScene {
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Gravity pulls objects downward, accelerating them until they bounce.",
    duration: 6.2,
    objects: [
      { id: `${id}_road`, kind: "road", x: 0, y: -2.0, scale: 1, appearAt: 0.2 },
      { id: `${id}_tree`, kind: "tree", x: -4.2, y: -0.5, scale: 1.5, appearAt: 0.2 },
      {
        id: `${id}_ball`,
        kind: "ball",
        x: 0,
        y: 1.9,
        scale: 1.2,
        color: "#EF4444",
        label: "Falling Ball",
        appearAt: 0.4,
        motion: "fall",
        motionStart: 1.0,
        motionDuration: 3.4,
        motionDist: 3.45,
      },
      { id: `${id}_g`, kind: "badge", x: 3.4, y: 0.6, scale: 1.2, color: "#F59E0B", text: "g = 9.8 m/s²", appearAt: 1.1, glowAt: 1.6 },
    ],
    flows: [
      { id: `${id}_gf`, from: [1.6, 1.5], to: [1.6, -1.2], color: "#F59E0B", label: "Gravity", appearAt: 0.9, duration: 0.9, particles: true },
    ],
  };
}

function buildAtomScene(id: string, title: string, isMolecule = false): VisualScene {
  if (isMolecule) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Atoms share electrons to form stable molecules like H₂O, CO₂, and O₂.",
      duration: 6.4,
      objects: [
        { id: `${id}_h2o`, kind: "molecule", moleculeKind: "h2o", x: -3.6, y: 0.2, scale: 1.55, label: "H₂O", appearAt: 0.2, glowAt: 2.0, accentColor: "#38BDF8" },
        { id: `${id}_co2`, kind: "molecule", moleculeKind: "co2", x: 0.2, y: 0.2, scale: 1.5, label: "CO₂", appearAt: 1.0 },
        { id: `${id}_o2`, kind: "molecule", moleculeKind: "o2", x: 3.9, y: 0.2, scale: 1.5, label: "O₂", appearAt: 1.8 },
      ],
      flows: [],
    };
  }
  return {
    id,
    title: truncate(title, 48),
    subtitle: "Electrons continuously orbit the dense nucleus at the center of an atom.",
    duration: 6.6,
    objects: [
      { id: `${id}_atom`, kind: "atom", x: 0, y: 0.1, scale: 2.4, color: "#EF4444", label: "Nucleus + Electrons", appearAt: 0.2, glowAt: 1.0 },
    ],
    flows: [],
  };
}

function buildMatrixScene(id: string, title: string, rawText: string, idx: number): VisualScene {
  const lower = `${title} ${rawText}`.toLowerCase();

  if (/identity/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "An identity matrix has 1s on the main diagonal and 0s everywhere else.",
      duration: 6.2,
      objects: [
        {
          id: `${id}_I`,
          kind: "matrix",
          x: 0,
          y: 0.15,
          scale: 1.85,
          color: "#FACC15",
          matrixRows: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
          matrixHighlight: "diag",
          label: "Identity Matrix I₃",
          appearAt: 0.3,
          glowAt: 1.5,
        },
      ],
      flows: [],
    };
  }

  if (/zero|null/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Every element inside a zero (null) matrix equals zero.",
      duration: 5.8,
      objects: [
        {
          id: `${id}_Z`,
          kind: "matrix",
          x: 0,
          y: 0.15,
          scale: 1.85,
          color: "#94A3B8",
          matrixRows: [["0", "0", "0"], ["0", "0", "0"], ["0", "0", "0"]],
          label: "Zero Matrix O",
          appearAt: 0.3,
        },
      ],
      flows: [],
    };
  }

  if (/transpose/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Transpose flips rows into columns and columns into rows.",
      duration: 6.5,
      objects: [
        {
          id: `${id}_A`,
          kind: "matrix",
          x: -2.8,
          y: 0.15,
          scale: 1.5,
          color: "#38BDF8",
          matrixRows: [["1", "2", "3"], ["4", "5", "6"]],
          matrixHighlight: "row",
          label: "Matrix A (2×3)",
          appearAt: 0.3,
        },
        {
          id: `${id}_AT`,
          kind: "matrix",
          x: 2.8,
          y: 0.15,
          scale: 1.45,
          color: "#A855F7",
          matrixRows: [["1", "4"], ["2", "5"], ["3", "6"]],
          matrixHighlight: "col",
          label: "Aᵀ (3×2)",
          appearAt: 1.4,
        },
      ],
      flows: [
        { id: `${id}_fl`, from: [-1.1, 0.2], to: [1.3, 0.2], color: "#F59E0B", label: "Flip", appearAt: 1.0, particles: true },
      ],
    };
  }

  if (/determinant/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "For a 2×2 matrix, determinant = ad − bc measures area scaling.",
      duration: 6.4,
      objects: [
        {
          id: `${id}_D`,
          kind: "matrix",
          x: -2.1,
          y: 0.15,
          scale: 1.85,
          color: "#F59E0B",
          matrixRows: [["a", "b"], ["c", "d"]],
          matrixHighlight: "diag",
          label: "det(A)",
          appearAt: 0.3,
        },
        {
          id: `${id}_eq`,
          kind: "equation",
          x: 2.6,
          y: 0.2,
          scale: 1.8,
          color: "#FDE047",
          text: "ad − bc",
          appearAt: 1.5,
          glowAt: 2.0,
        },
      ],
      flows: [
        { id: `${id}_fl`, from: [-0.4, 0.2], to: [1.2, 0.2], color: "#F59E0B", appearAt: 1.1, particles: true },
      ],
    };
  }

  if (/add|subtract/.test(lower)) {
    const isSub = /subtract/.test(lower);
    return {
      id,
      title: truncate(title, 48),
      subtitle: isSub
        ? "Subtract corresponding entries in matching positions."
        : "Add corresponding entries in matching positions.",
      duration: 6.6,
      objects: [
        { id: `${id}_A`, kind: "matrix", x: -4.1, y: 0.15, scale: 1.4, color: "#38BDF8", matrixRows: [["2", "4"], ["1", "3"]], label: "A", appearAt: 0.2 },
        { id: `${id}_op`, kind: "equation", x: -2.2, y: 0.2, scale: 1.7, color: "#F8FAFC", text: isSub ? "−" : "+", appearAt: 0.7 },
        { id: `${id}_B`, kind: "matrix", x: -0.3, y: 0.15, scale: 1.4, color: "#10B981", matrixRows: [["1", "2"], ["5", "1"]], label: "B", appearAt: 0.9 },
        { id: `${id}_eq`, kind: "equation", x: 1.6, y: 0.2, scale: 1.7, color: "#F8FAFC", text: "=", appearAt: 1.7 },
        {
          id: `${id}_C`,
          kind: "matrix",
          x: 3.8,
          y: 0.15,
          scale: 1.4,
          color: "#F59E0B",
          matrixRows: isSub ? [["1", "2"], ["-4", "2"]] : [["3", "6"], ["6", "4"]],
          label: isSub ? "A − B" : "A + B",
          appearAt: 2.1,
          glowAt: 2.6,
        },
      ],
      flows: [],
    };
  }

  if (/multipl|dot|product/.test(lower) || idx % 2 === 1) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Each entry multiplies a highlighted row of A with a column of B.",
      duration: 7.2,
      objects: [
        { id: `${id}_A`, kind: "matrix", x: -4.2, y: 0.15, scale: 1.38, color: "#38BDF8", matrixRows: [["1", "2"], ["3", "4"]], matrixHighlight: "row", label: "Row of A", appearAt: 0.2 },
        { id: `${id}_x`, kind: "equation", x: -2.3, y: 0.2, scale: 1.6, color: "#F8FAFC", text: "×", appearAt: 0.6 },
        { id: `${id}_B`, kind: "matrix", x: -0.4, y: 0.15, scale: 1.38, color: "#A855F7", matrixRows: [["5", "6"], ["7", "8"]], matrixHighlight: "col", label: "Col of B", appearAt: 0.8 },
        { id: `${id}_eq`, kind: "equation", x: 1.5, y: 0.2, scale: 1.6, color: "#F8FAFC", text: "=", appearAt: 1.6 },
        { id: `${id}_C`, kind: "matrix", x: 3.8, y: 0.15, scale: 1.38, color: "#10B981", matrixRows: [["19", "22"], ["43", "50"]], label: "Product AB", appearAt: 2.0, glowAt: 2.6 },
      ],
      flows: [
        { id: `${id}_fl`, from: [-0.4, 1.35], to: [3.8, 1.35], color: "#10B981", curved: -0.5, appearAt: 1.8, particles: true },
      ],
    };
  }

  return {
    id,
    title: truncate(title, 48),
    subtitle: "A matrix arranges numbers into structured rows and columns.",
    duration: 6.2,
    objects: [
      {
        id: `${id}_M`,
        kind: "matrix",
        x: 0,
        y: 0.15,
        scale: 1.9,
        color: PALETTE[idx % PALETTE.length]!,
        matrixRows: [["2", "4", "6"], ["1", "3", "5"]],
        matrixHighlight: idx % 3 === 0 ? "row" : "col",
        label: "2 × 3 Matrix",
        appearAt: 0.3,
        glowAt: 1.8,
      },
    ],
    flows: [],
  };
}

const ALG_BLUE = "#2563EB";
const ALG_ORANGE = "#EA580C";
const ALG_GREEN = "#16A34A";
const ALG_PURPLE = "#7C3AED";

function extractCaptionAndBody(rawText: string): { caption: string; body: string; bullets: string[]; equations: string[] } {
  const lines = rawText.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  const captions: string[] = [];
  const bullets: string[] = [];
  const equations: string[] = [];
  const kept: string[] = [];
  let capturingVo = false;

  for (const line of lines) {
    const voMatch = line.match(/^(?:voice[\s\-]?over|narration)\s*:\s*(.*)$/i);
    if (voMatch) {
      const rest = (voMatch[1] ?? "").replace(/^["“”']|["“”']$/g, "").trim();
      if (rest) {
        captions.push(rest);
        capturingVo = false;
      } else {
        capturingVo = true;
      }
      continue;
    }
    if (capturingVo) {
      captions.push(line.replace(/^["“”']|["“”']$/g, "").trim());
      if (/["”']$/.test(line)) capturingVo = false;
      continue;
    }
    if (/^[-*•]\s+/.test(line)) {
      bullets.push(line.replace(/^[-*•]\s+/, "").trim());
    } else if (line.includes("=") && line.length <= 64 && !line.endsWith(":")) {
      equations.push(line);
    }
    kept.push(line.replace(/^[-*•]\s+/, ""));
  }

  const caption = captions.join(" ").trim();
  return { caption, body: kept.join(" "), bullets, equations };
}

function stripMetaSections(prompt: string): string {
  const m = prompt.match(/^\s*#{1,3}\s*(?:STRICT\s+VISUAL\s+GENERATION\s+RULES|VISUAL\s+GENERATION\s+RULES|VIDEO\s+REQUIREMENTS|FINAL\s+OUTPUT|IMPORTANT|OUTPUT)\b/im);
  if (m && m.index !== undefined && m.index > 0) {
    return prompt.slice(0, m.index).trim();
  }
  return prompt;
}

function buildFourRegionsObjs(
  id: string,
  cx: number,
  cy: number,
  aLen: number,
  bLen: number,
  labels: [string, string, string, string],
  appearAt = 0.25,
): VisualObj[] {
  const total = aLen + bLen;
  const left = cx - total / 2;
  const top = cy + total / 2;
  return [
    { id: `${id}_r1`, kind: "rect_box", x: left + aLen / 2, y: top - aLen / 2, boxW: aLen, boxH: aLen, color: ALG_BLUE, text: labels[0], appearAt },
    { id: `${id}_r2`, kind: "rect_box", x: left + aLen + bLen / 2, y: top - aLen / 2, boxW: bLen, boxH: aLen, color: ALG_ORANGE, text: labels[1], appearAt: appearAt + 0.25 },
    { id: `${id}_r3`, kind: "rect_box", x: left + aLen / 2, y: top - aLen - bLen / 2, boxW: aLen, boxH: bLen, color: ALG_GREEN, text: labels[2], appearAt: appearAt + 0.5 },
    { id: `${id}_r4`, kind: "rect_box", x: left + aLen + bLen / 2, y: top - aLen - bLen / 2, boxW: bLen, boxH: bLen, color: ALG_PURPLE, text: labels[3], appearAt: appearAt + 0.75 },
    // Edge dimension labels
    { id: `${id}_ta`, kind: "equation", x: left + aLen / 2, y: top + 0.34, color: ALG_BLUE, text: "a", scale: 0.75, appearAt: appearAt + 0.1 },
    { id: `${id}_tb`, kind: "equation", x: left + aLen + bLen / 2, y: top + 0.34, color: ALG_ORANGE, text: "b", scale: 0.75, appearAt: appearAt + 0.1 },
    { id: `${id}_la`, kind: "equation", x: left - 0.34, y: top - aLen / 2, color: ALG_BLUE, text: "a", scale: 0.75, appearAt: appearAt + 0.1 },
    { id: `${id}_lb`, kind: "equation", x: left - 0.34, y: top - aLen - bLen / 2, color: ALG_GREEN, text: "b", scale: 0.75, appearAt: appearAt + 0.1 },
  ];
}

function buildAlgebraIdentityScene(id: string, title: string, rawText: string, docA: number, docB: number): VisualScene {
  const t = title.toLowerCase();
  const parsed = extractCaptionAndBody(rawText);
  const subtitle = truncate(parsed.caption || parsed.body || title, 128);

  // 1. Opening
  if (/opening|introduce|problem|intro/.test(t)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: subtitle || "What does (a + b)² mean? Multiplying (a + b) by itself!",
      background: "#F8FAFC",
      duration: 6.0,
      objects: [
        { id: `${id}_a`, kind: "rect_box", x: -2.4, y: 1.0, boxW: 2.3, boxH: 0.9, color: ALG_BLUE, text: "a", appearAt: 0.2, motion: "slide_to", motionStart: 0.8, motionDuration: 0.8, toX: -0.75, toY: 1.0 },
        { id: `${id}_b`, kind: "rect_box", x: 2.2, y: 1.0, boxW: 1.4, boxH: 0.9, color: ALG_ORANGE, text: "b", appearAt: 0.3, motion: "slide_to", motionStart: 0.8, motionDuration: 0.8, toX: 1.1, toY: 1.0 },
        { id: `${id}_e1`, kind: "badge", x: 0, y: -0.35, color: ALG_BLUE, text: "(a + b)²  =  (a + b) × (a + b)", appearAt: 1.8 },
        { id: `${id}_e2`, kind: "equation", x: 0, y: -1.35, color: "#475569", text: "Squaring means multiplying a quantity by itself", scale: 0.56, appearAt: 2.6 },
      ],
      flows: [],
    };
  }

  // 2. Build the Large Square
  if (/build|large square/.test(t) && !/divide/.test(t)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: subtitle || "A large square with width (a + b) and height (a + b).",
      background: "#F8FAFC",
      duration: 6.0,
      objects: [
        { id: `${id}_sq`, kind: "rect_box", x: 0, y: 0.25, boxW: 3.6, boxH: 3.6, color: "#DBEAFE", fillOpacity: 0.75, text: "", appearAt: 0.3 },
        { id: `${id}_lb`, kind: "equation", x: 0, y: 0.25, color: "#0F172A", text: "Area = (a + b)²", scale: 0.75, appearAt: 1.0 },
        { id: `${id}_ta`, kind: "equation", x: -0.7, y: 2.35, color: ALG_BLUE, text: "a", scale: 0.75, appearAt: 0.4 },
        { id: `${id}_tb`, kind: "equation", x: 1.1, y: 2.35, color: ALG_ORANGE, text: "b", scale: 0.75, appearAt: 0.5 },
        { id: `${id}_la`, kind: "equation", x: -2.15, y: 0.9, color: ALG_BLUE, text: "a", scale: 0.75, appearAt: 0.4 },
        { id: `${id}_lb2`, kind: "equation", x: -2.15, y: -0.85, color: ALG_GREEN, text: "b", scale: 0.75, appearAt: 0.5 },
        { id: `${id}_w`, kind: "badge", x: 0, y: -2.0, color: ALG_BLUE, text: "Width = Height = a + b", appearAt: 1.5 },
      ],
      flows: [],
    };
  }

  // 3. Divide the Square into Four Regions
  if (/divide|four region|split/.test(t)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: subtitle || "One large square becomes four regions: a², ab, ab, and b².",
      background: "#F8FAFC",
      duration: 6.8,
      objects: [
        ...buildFourRegionsObjs(id, -1.6, 0.2, 2.2, 1.35, ["a²", "ab", "ab", "b²"], 0.2),
        { id: `${id}_l1`, kind: "badge", x: 3.1, y: 1.35, color: ALG_BLUE, text: "Region 1: a × a = a²", appearAt: 0.6 },
        { id: `${id}_l2`, kind: "badge", x: 3.1, y: 0.55, color: ALG_ORANGE, text: "Region 2: b × a = ab", appearAt: 1.0 },
        { id: `${id}_l3`, kind: "badge", x: 3.1, y: -0.25, color: ALG_GREEN, text: "Region 3: a × b = ab", appearAt: 1.4 },
        { id: `${id}_l4`, kind: "badge", x: 3.1, y: -1.05, color: ALG_PURPLE, text: "Region 4: b × b = b²", appearAt: 1.8 },
      ],
      flows: [],
    };
  }

  // 4. Explain Each Area Visually
  if (/explain/.test(t) && /area/.test(t)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: subtitle || "Each region's area equals its width multiplied by its height.",
      background: "#F8FAFC",
      duration: 6.8,
      objects: [
        ...buildFourRegionsObjs(id, -3.5, 0.2, 1.6, 1.0, ["a²", "ab", "ab", "b²"], 0.2),
        { id: `${id}_c1`, kind: "badge", x: 2.2, y: 1.4, color: ALG_BLUE, text: "Blue Square: a × a = a²", appearAt: 0.8 },
        { id: `${id}_c2`, kind: "badge", x: 2.2, y: 0.55, color: ALG_ORANGE, text: "Orange Rect: b × a = ab", appearAt: 1.4 },
        { id: `${id}_c3`, kind: "badge", x: 2.2, y: -0.3, color: ALG_GREEN, text: "Green Rect: a × b = ab", appearAt: 2.0 },
        { id: `${id}_c4`, kind: "badge", x: 2.2, y: -1.15, color: ALG_PURPLE, text: "Purple Square: b × b = b²", appearAt: 2.6 },
      ],
      flows: [],
    };
  }

  // 5. Combine the Areas
  if (/combine/.test(t)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: subtitle || "Add all four regions and combine ab + ab into 2ab!",
      background: "#F8FAFC",
      duration: 6.8,
      objects: [
        ...buildFourRegionsObjs(id, 0, 1.15, 1.45, 0.9, ["a²", "ab", "ab", "b²"], 0.2),
        { id: `${id}_row`, kind: "badge", x: 0, y: -0.65, color: ALG_ORANGE, text: "a² + ab + ab + b²", appearAt: 1.2 },
        { id: `${id}_fin`, kind: "badge", x: 0, y: -1.55, color: ALG_PURPLE, text: "(a + b)²  =  a² + 2ab + b²", appearAt: 2.5 },
      ],
      flows: [],
    };
  }

  // 6. Real Numerical Example
  if (/numerical|number|example|check/.test(t)) {
    const a = docA;
    const b = docB;
    const total = a + b;
    const a2 = a * a;
    const ab = a * b;
    const b2 = b * b;
    const sq = total * total;
    const unit = Math.min(0.7, 3.4 / total);
    return {
      id,
      title: truncate(`Let a = ${a} and b = ${b}`, 48),
      subtitle: subtitle || `(${a} + ${b})² = ${sq} and ${a2} + ${ab} + ${ab} + ${b2} = ${sq}!`,
      background: "#F8FAFC",
      duration: 6.8,
      objects: [
        ...buildFourRegionsObjs(id, -2.8, 0.25, a * unit, b * unit, [`${a}×${a}=${a2}`, `${b}×${a}=${ab}`, `${a}×${b}=${ab}`, `${b}×${b}=${b2}`], 0.2),
        { id: `${id}_s1`, kind: "badge", x: 2.5, y: 1.2, color: ALG_BLUE, text: `(${a} + ${b})² = ${a}² + 2(${a}×${b}) + ${b}²`, appearAt: 1.0 },
        { id: `${id}_s2`, kind: "badge", x: 2.5, y: 0.35, color: ALG_GREEN, text: `= ${a2} + ${2 * ab} + ${b2} = ${sq}`, appearAt: 1.8 },
        { id: `${id}_s3`, kind: "badge", x: 2.5, y: -0.6, color: ALG_PURPLE, text: `Direct Check: ${total} × ${total} = ${sq} ✓`, appearAt: 2.6 },
      ],
      flows: [],
    };
  }

  // 7. Garden Application
  if (/garden|real-world|application/.test(t)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: subtitle || "Calculate the total area of a square garden using the same formula!",
      background: "#F8FAFC",
      duration: 6.6,
      objects: [
        ...buildFourRegionsObjs(id, -1.6, 0.2, 2.2, 1.35, ["Main\nGarden\na²", "Flower\nBed\nab", "Grass\nLawn\nab", "Corner\nPlot\nb²"], 0.2),
        { id: `${id}_g1`, kind: "badge", x: 3.1, y: 1.2, color: ALG_BLUE, text: "Main Garden = a²", appearAt: 0.8 },
        { id: `${id}_g2`, kind: "badge", x: 3.1, y: 0.4, color: ALG_ORANGE, text: "Flower Bed = ab", appearAt: 1.2 },
        { id: `${id}_g3`, kind: "badge", x: 3.1, y: -0.4, color: ALG_GREEN, text: "Grass Lawn = ab", appearAt: 1.6 },
        { id: `${id}_g4`, kind: "badge", x: 3.1, y: -1.2, color: ALG_PURPLE, text: "Corner Plot = b²", appearAt: 2.0 },
      ],
      flows: [],
    };
  }

  // 8. Final Recap
  return {
    id,
    title: truncate(title, 48),
    subtitle: subtitle || "One big square. Four smaller areas. One powerful algebraic identity!",
    background: "#F8FAFC",
    duration: 6.4,
    objects: [
      ...buildFourRegionsObjs(id, 0, 0.9, 1.7, 1.05, ["a²", "ab", "ab", "b²"], 0.2),
      { id: `${id}_fin`, kind: "badge", x: 0, y: -1.1, color: ALG_PURPLE, text: "(a + b)²  =  a² + 2ab + b²", appearAt: 1.2 },
      { id: `${id}_tag`, kind: "equation", x: 0, y: -1.85, color: "#475569", text: "One big square. Four smaller areas. One powerful algebraic identity!", scale: 0.5, appearAt: 1.9 },
    ],
    flows: [],
  };
}

function buildDynamicStoryboardScene(id: string, title: string, rawText: string, idx: number): VisualScene {
  const { caption, body, bullets, equations } = extractCaptionAndBody(rawText);
  const colors = [ALG_BLUE, ALG_ORANGE, ALG_GREEN, ALG_PURPLE];
  const objects: VisualObj[] = [];
  const flows: VisualFlow[] = [];

  const eqList = equations.slice(0, 2);
  const items = (bullets.length > 0
    ? bullets
    : body
        .split(/(?<=[.!?])\s+/)
        .map((s) => s.trim())
        .filter((s) => s.length >= 6)
  ).slice(0, 4);

  eqList.forEach((eq, i) => {
    objects.push({
      id: `${id}_eq_${i}`,
      kind: "badge",
      x: 0,
      y: items.length > 0 ? 1.55 - i * 0.72 : 0.45 - i * 0.85,
      color: colors[(idx + i) % colors.length]!,
      text: truncate(eq, 46),
      appearAt: 0.25 + i * 0.45,
    });
  });

  if (items.length <= 2) {
    items.forEach((item, i) => {
      objects.push({
        id: `${id}_cd_${i}`,
        kind: "card",
        x: 0,
        y: (eqList.length > 0 ? -0.35 : 0.5) - i * 1.28,
        boxW: 7.4,
        boxH: 1.0,
        color: colors[(idx + i) % colors.length]!,
        text: truncate(item, 92),
        appearAt: 0.55 + i * 0.45,
      });
    });
  } else {
    const positions: Array<[number, number]> = [
      [-2.9, eqList.length > 0 ? -0.1 : 0.85],
      [2.9, eqList.length > 0 ? -0.1 : 0.85],
      [-2.9, eqList.length > 0 ? -1.45 : -0.65],
      [2.9, eqList.length > 0 ? -1.45 : -0.65],
    ];
    items.forEach((item, i) => {
      const [px, py] = positions[i]!;
      objects.push({
        id: `${id}_cd_${i}`,
        kind: "card",
        x: px,
        y: py,
        boxW: 5.1,
        boxH: 1.05,
        color: colors[(idx + i) % colors.length]!,
        text: truncate(item, 72),
        appearAt: 0.45 + i * 0.42,
      });
      if (i === 1) {
        flows.push({
          id: `${id}_fl_01`,
          from: [-0.25, py],
          to: [0.25, py],
          color: "#64748B",
          appearAt: 0.85,
          duration: 0.4,
        });
      }
      if (i === 3) {
        flows.push({
          id: `${id}_fl_23`,
          from: [-0.25, py],
          to: [0.25, py],
          color: "#64748B",
          appearAt: 1.7,
          duration: 0.4,
        });
      }
    });
  }

  if (objects.length === 0) {
    objects.push({
      id: `${id}_solo`,
      kind: "card",
      x: 0,
      y: 0.2,
      boxW: 7.4,
      boxH: 1.2,
      color: colors[idx % colors.length]!,
      text: truncate(body || title, 100),
      appearAt: 0.25,
    });
  }

  return {
    id,
    title: truncate(title, 48),
    subtitle: truncate(caption || items[0] || body || title, 128),
    background: "#F8FAFC",
    duration: 5.6 + Math.min(3, items.length) * 0.45,
    objects,
    flows,
  };
}

function parseSections(prompt: string): {
  title: string;
  hasExplicitScenes: boolean;
  sections: Array<{ title: string; text: string }>;
} {
  const cleanedPrompt = stripMetaSections(prompt);
  const lines = cleanedPrompt
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);

  let videoTitle = "";
  let hasExplicitScenes = false;
  let expectingTitle = false;
  const sections: Array<{ title: string; text: string }> = [];
  let current: { title: string; parts: string[] } | null = null;

  for (const line of lines) {
    if (/^#\s*video\s*title/i.test(line)) {
      expectingTitle = true;
      continue;
    }
    if (expectingTitle) {
      videoTitle = line.replace(/^#+\s*/, "");
      expectingTitle = false;
      continue;
    }
    const m = line.match(/^#{1,3}\s*(?:scene\s*\d+\s*[:\-–]?\s*|\d+\s*[\.\):\-–]\s*)?(.*)$/i);
    if (m) {
      hasExplicitScenes = true;
      if (current) sections.push({ title: current.title, text: current.parts.join("\n") });
      current = { title: (m[1] || `Scene ${sections.length + 1}`).trim(), parts: [] };
      continue;
    }
    const m2 = line.match(/^scene\s*\d+\s*[:\-–]\s*(.+)$/i);
    if (m2) {
      hasExplicitScenes = true;
      if (current) sections.push({ title: current.title, text: current.parts.join("\n") });
      current = { title: m2[1]!.trim(), parts: [] };
      continue;
    }
    if (current) current.parts.push(line);
    else if (!videoTitle && line.length < 110 && lines.length > 1) videoTitle = line;
    else current = { title: videoTitle || shortLabel(line, 4), parts: [line] };
  }
  if (current) sections.push({ title: current.title, text: current.parts.join("\n") });

  if (sections.length === 0) {
    return {
      title: videoTitle || shortLabel(cleanedPrompt, 5) || "Animation",
      hasExplicitScenes: false,
      sections: [{ title: shortLabel(cleanedPrompt, 5) || "Animation", text: cleanedPrompt }],
    };
  }
  return {
    title: videoTitle || sections[0]!.title,
    hasExplicitScenes,
    sections: sections.slice(0, MAX_SCENES),
  };
}

function planSingleScene(id: string, title: string, text: string, idx: number): VisualScene {
  const lower = `${title} ${text}`.toLowerCase();
  const nums = extractNumbers(text);

  // Arithmetic patterns
  const addMatch = text.match(/(\d{1,2})\s*\+\s*(\d{1,2})/);
  if (addMatch) return buildAdditionScene(id, title, Number(addMatch[1]), Number(addMatch[2]));
  const subMatch = text.match(/(\d{1,2})\s*[-−]\s*(\d{1,2})/);
  if (subMatch) return buildSubtractionScene(id, title, Number(subMatch[1]), Number(subMatch[2]));
  const mulMatch = text.match(/(\d{1,2})\s*[×x*]\s*(\d{1,2})/i);
  if (mulMatch) return buildMultiplicationScene(id, title, Number(mulMatch[1]), Number(mulMatch[2]));
  const divMatch = text.match(/(\d{1,2})\s*[÷/]\s*(\d{1,2})/);
  if (divMatch && /divid|share|split|equal/i.test(lower)) {
    return buildDivisionScene(id, title, Number(divMatch[1]), Number(divMatch[2]));
  }
  const fracMatch = text.match(/(\d{1,2})\s*\/\s*(\d{1,2})/);
  if (fracMatch || /fraction|pizza\s*slice/.test(lower)) {
    return buildFractionsScene(id, title, Number(fracMatch?.[1] ?? 1), Number(fracMatch?.[2] ?? 4));
  }

  if (/addition|sum\s+of|\badd\b.*apple/.test(lower)) {
    return buildAdditionScene(id, title, nums[0] ?? 2, nums[1] ?? 3);
  }
  if (/subtract|take\s+away|minus/.test(lower)) {
    return buildSubtractionScene(id, title, nums[0] ?? 6, nums[1] ?? 2);
  }
  if (/multipl|times\s+table/.test(lower)) {
    return buildMultiplicationScene(id, title, nums[0] ?? 3, nums[1] ?? 3);
  }
  if (/divis|divide|share\s+equally/.test(lower)) {
    return buildDivisionScene(id, title, nums[0] ?? 8, nums[1] ?? 2);
  }
  if (/pythagor|right\s+triangle|hypotenuse/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "The squares on sides a and b add up to the square on hypotenuse c.",
      duration: 6.8,
      objects: [
        { id: `${id}_py`, kind: "triangle_pythagoras", x: -1.4, y: 0.1, scale: 1.35, appearAt: 0.2 },
        { id: `${id}_eq`, kind: "badge", x: 3.1, y: 0.4, scale: 1.4, color: "#8B5CF6", text: "a² + b² = c²", appearAt: 1.8, glowAt: 2.2 },
      ],
      flows: [],
    };
  }
  if (/water\s*cycle|evaporat|condens|precipit/.test(lower)) return buildWaterCycleScene(id, title);
  if (/solar\s*system|planet|orbit/.test(lower)) return buildSolarSystemScene(id, title);
  if (/photosynth/.test(lower)) return buildPhotosynthesisScene(id, title);
  if (/electric|circuit|bulb|battery|current/.test(lower)) return buildElectricityScene(id, title);
  if (/computer|cpu|keyboard|monitor|processing/.test(lower)) return buildComputerScene(id, title);
  if (/gravity|free\s*fall|falling/.test(lower)) return buildGravityScene(id, title);
  if (/\bcar\b|\bvehicle\b|velocity|\bspeed\b|\bmotion\b/.test(lower)) return buildCarMotionScene(id, title);
  if (/molecul|h2o|co2|chemical\s*bond/.test(lower)) return buildAtomScene(id, title, true);
  if (/\batom\b|electron|nucleus/.test(lower)) return buildAtomScene(id, title, false);
  if (/\bmatrix\b|\bmatrices\b|\bdeterminant\b|\btranspose\b/.test(lower)) {
    return buildMatrixScene(id, title, text, idx);
  }
  if (/bar\s*graph|bar\s*chart/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Each bar's height visually compares the value of each category.",
      duration: 6.2,
      objects: [{ id: `${id}_bc`, kind: "bar_chart", x: 0, y: 0.05, scale: 1.25, label: "Bar Chart", appearAt: 0.2 }],
      flows: [],
    };
  }
  if (/pie\s*chart/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Each slice shows its proportional share of the whole pie.",
      duration: 6.2,
      objects: [{ id: `${id}_pc`, kind: "pie_chart", x: 0, y: 0.1, scale: 1.25, label: "Pie Chart", appearAt: 0.2 }],
      flows: [],
    };
  }
  if (/\barea\b|perimeter/.test(lower)) {
    const r = Math.max(2, Math.min(4, nums[0] ?? 3));
    const c = Math.max(2, Math.min(6, nums[1] ?? 4));
    return {
      id,
      title: truncate(title, 48),
      subtitle: `Counting ${r} × ${c} = ${r * c} unit squares fills the entire area.`,
      duration: 6.4,
      objects: [
        { id: `${id}_ag`, kind: "area_grid", x: -0.9, y: 0.1, scale: 1.35, rows: r, cols: c, label: `${r}×${c} = ${r * c}`, appearAt: 0.2 },
        { id: `${id}_bd`, kind: "badge", x: 3.4, y: 0.2, scale: 1.25, color: "#F59E0B", text: `Area = ${r * c}`, appearAt: 2.0, glowAt: 2.4 },
      ],
      flows: [],
    };
  }
  if (/probab|dice|\bdie\b|chance/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "A fair die has 6 equally likely faces — each has a 1/6 chance.",
      duration: 6.2,
      objects: [
        { id: `${id}_d1`, kind: "die", x: -3.2, y: 0.2, scale: 1.35, value: 1, appearAt: 0.2 },
        { id: `${id}_d2`, kind: "die", x: 0, y: 0.2, scale: 1.35, value: 4, appearAt: 0.8 },
        { id: `${id}_d3`, kind: "die", x: 3.2, y: 0.2, scale: 1.35, value: 6, appearAt: 1.4, glowAt: 2.0, accentColor: "#10B981" },
        { id: `${id}_bd`, kind: "badge", x: 0, y: 2.1, scale: 1.25, color: "#8B5CF6", text: "P = 1 / 6", appearAt: 2.2 },
      ],
      flows: [],
    };
  }
  if (/number\s*line/.test(lower)) {
    return {
      id,
      title: truncate(title, 48),
      subtitle: "Hopping along the number line shows addition as movement to the right.",
      duration: 6.0,
      objects: [{ id: `${id}_nl`, kind: "number_line", x: 0, y: 0.2, scale: 1.2, hopFrom: nums[0] ?? 2, hopTo: Math.min(10, (nums[0] ?? 2) + (nums[1] ?? 4)), appearAt: 0.2 }],
      flows: [],
    };
  }
  if (/graph|plot|sin\(|cos\(|x\^2|parabola/.test(lower)) {
    const expr = /sin/i.test(text) ? "sin(x) * 2" : /cos/i.test(text) ? "cos(x) * 2" : "x^2 * 0.25";
    return {
      id,
      title: truncate(title, 48),
      subtitle: "A moving point traces the curve on the coordinate axes.",
      duration: 6.4,
      objects: [
        { id: `${id}_gx`, kind: "axes_graph", x: 0, y: 0.05, scale: 1.35, color: "#38BDF8", expression: expr, label: `y = ${expr}`, appearAt: 0.2 },
      ],
      flows: [],
    };
  }

  return buildDynamicStoryboardScene(id, title, text, idx);
}

/**
 * Main visual-first planner:
 * - Zero glowing-sphere clones: every unrecognized prompt gets a dynamic storyboard
 * - Document-level topic lock for algebraic identities & matrices
 * - Unified bright educational light theme
 */
export function buildVisualStory(
  prompt: string,
  opts: { title?: string; width?: number; height?: number; fps?: number } = {},
): VisualStory {
  const trimmed = prompt.trim();
  const parsed = parseSections(trimmed);
  const overallTitle = opts.title?.trim() || parsed.title || "Visual Animation";

  const isAlgebraIdentity =
    /\(\s*a\s*[+-]\s*b\s*\)\s*(?:²|\^\s*2)/i.test(trimmed) ||
    /\(\s*a\s*\+\s*b\s*\)\s*\(\s*a\s*-\s*b\s*\)/i.test(trimmed) ||
    (/algebraic\s+identity/i.test(trimmed) && /a²|a\^2/i.test(trimmed) && /b²|b\^2/i.test(trimmed));

  const aMatch = trimmed.match(/\ba\s*=\s*(\d+)/i);
  const bMatch = trimmed.match(/\bb\s*=\s*(\d+)/i);
  const docA = aMatch ? Math.max(1, Math.min(6, Number(aMatch[1]))) : 3;
  const docB = bMatch ? Math.max(1, Math.min(6, Number(bMatch[1]))) : 2;

  const isMatrixScript = !isAlgebraIdentity && /\bmatrix\b|\bmatrices\b/i.test(trimmed) && parsed.hasExplicitScenes;
  const scenes = parsed.sections.map((sec, idx) =>
    isAlgebraIdentity
      ? buildAlgebraIdentityScene(`vscene_${idx + 1}`, sec.title, sec.text, docA, docB)
      : isMatrixScript
        ? buildMatrixScene(`vscene_${idx + 1}`, sec.title, sec.text, idx)
        : planSingleScene(`vscene_${idx + 1}`, sec.title, sec.text, idx),
  );

  return {
    title: truncate(overallTitle, 100),
    width: opts.width ?? 1280,
    height: opts.height ?? 720,
    fps: opts.fps ?? 30,
    theme: "light",
    scenes: scenes.length > 0 ? scenes : [buildDynamicStoryboardScene("vscene_1", overallTitle, trimmed, 0)],
  };
}
