export type VisualKind =
  | "apple"
  | "banana"
  | "orange"
  | "mango"
  | "pizza"
  | "chocolate"
  | "car"
  | "bus"
  | "bicycle"
  | "human"
  | "stickman"
  | "house"
  | "tree"
  | "basket"
  | "box"
  | "ball"
  | "book"
  | "die"
  | "sun"
  | "cloud"
  | "rain"
  | "planet"
  | "ocean"
  | "atom"
  | "molecule"
  | "battery"
  | "bulb"
  | "keyboard"
  | "cpu"
  | "monitor"
  | "matrix"
  | "bar_chart"
  | "pie_chart"
  | "area_grid"
  | "axes_graph"
  | "number_line"
  | "triangle_pythagoras"
  | "road"
  | "node"
  | "circle"
  | "square"
  | "rectangle"
  | "triangle"
  | "equation"
  | "badge"
  | "rect_box"
  | "card";

export type VisualMotion =
  | "none"
  | "move_right"
  | "move_left"
  | "move_up"
  | "move_down"
  | "bounce"
  | "fall"
  | "orbit"
  | "spin"
  | "pulse"
  | "walk"
  | "slide_to";

export type VisualObj = {
  id: string;
  kind: VisualKind;
  x: number; // Manim coords [-6.5, 6.5]
  y: number; // Manim coords [-3.3, 3.3]
  scale?: number;
  color?: string;
  accentColor?: string;
  label?: string; // Short 1-3 word label ONLY
  labelPos?: "bottom" | "top" | "center";
  appearAt: number; // seconds within scene
  appearDuration?: number;
  motion?: VisualMotion;
  motionStart?: number;
  motionDuration?: number;
  motionDist?: number;
  toX?: number;
  toY?: number;
  orbitRadius?: number;
  orbitSpeed?: number;
  orbitPhase?: number;
  glowAt?: number;
  // Type-specific structured props
  value?: number; // die face, pizza numerator, bar highlight
  total?: number; // pizza denominator, chocolate cols
  rows?: number; // area_grid / chocolate rows
  cols?: number; // area_grid / chocolate cols
  text?: string; // equation / badge short text
  matrixRows?: string[][];
  matrixHighlight?: "none" | "row" | "col" | "diag" | "all";
  matrixHighlightIndex?: number;
  chartValues?: Array<{ label: string; value: number; color: string }>;
  expression?: string;
  ring?: boolean; // Saturn ring on planet
  hopFrom?: number;
  hopTo?: number;
  moleculeKind?: "h2o" | "co2" | "o2";
  powerOn?: boolean;
  boxW?: number;
  boxH?: number;
  fillOpacity?: number;
};

export type VisualFlow = {
  id: string;
  from: [number, number];
  to: [number, number];
  color?: string;
  label?: string; // 1-2 words max
  appearAt: number;
  duration?: number;
  particles?: boolean;
  dashed?: boolean;
  curved?: number; // perpendicular curve amount
  doubleHead?: boolean;
};

export type VisualScene = {
  id: string;
  title: string; // short scene title (badge top-left)
  subtitle: string; // ONE concise bottom line explaining the visual
  background?: string;
  duration: number;
  objects: VisualObj[];
  flows: VisualFlow[];
};

export type VisualStory = {
  title: string;
  width: number;
  height: number;
  fps: number;
  theme?: "light" | "dark";
  scenes: VisualScene[];
};
