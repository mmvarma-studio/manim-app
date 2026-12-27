import type { VisualFlow, VisualObj } from "./types";

function easeOutCubic(t: number): number {
  const c = Math.max(0, Math.min(1, t));
  return 1 - Math.pow(1 - c, 3);
}

function easeInOutCubic(t: number): number {
  const c = Math.max(0, Math.min(1, t));
  return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
}

function roundRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  const rr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

function safeEvalMath(expr: string, x: number): number {
  const normalized = expr
    .toLowerCase()
    .replace(/\^/g, "**")
    .replace(/\bsin\b/g, "Math.sin")
    .replace(/\bcos\b/g, "Math.cos")
    .replace(/\btan\b/g, "Math.tan")
    .replace(/\babs\b/g, "Math.abs")
    .replace(/\bsqrt\b/g, "Math.sqrt")
    .replace(/\blog\b/g, "Math.log")
    .replace(/\bexp\b/g, "Math.exp")
    .replace(/\bpi\b/g, "Math.PI");
  if (!/^[0-9x+\-*/().,\sMathsincoabqrtlgexpPI]+$/.test(normalized)) {
    return x * x * 0.25;
  }
  try {
    const fn = new Function("x", `return (${normalized});`) as (v: number) => number;
    const out = fn(x);
    return Number.isFinite(out) ? out : NaN;
  } catch {
    return NaN;
  }
}

export function drawVisualGrid(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  light = false,
) {
  ctx.save();
  ctx.strokeStyle = light ? "rgba(148, 163, 184, 0.24)" : "rgba(148, 163, 184, 0.065)";
  ctx.lineWidth = 1;
  const cx = width / 2;
  const cy = height / 2;
  for (let gx = -7; gx <= 7; gx++) {
    const x = cx + gx * unit;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, height);
    ctx.stroke();
  }
  for (let gy = -4; gy <= 4; gy++) {
    const y = cy + gy * unit;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }
  ctx.restore();
}

export function drawVisualFlow(
  ctx: CanvasRenderingContext2D,
  flow: VisualFlow,
  localTime: number,
  cx: number,
  cy: number,
  unit: number,
) {
  if (localTime < flow.appearAt) return;
  const dur = Math.max(0.2, flow.duration ?? 0.7);
  const p = Math.min(1, (localTime - flow.appearAt) / dur);
  const e = easeInOutCubic(p);

  const x1 = cx + flow.from[0] * unit;
  const y1 = cy - flow.from[1] * unit;
  const x2 = cx + flow.to[0] * unit;
  const y2 = cy - flow.to[1] * unit;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy) || 1;
  const nx = -dy / len;
  const ny = dx / len;
  const curve = (flow.curved ?? 0) * unit;
  const cpx = (x1 + x2) / 2 + nx * curve;
  const cpy = (y1 + y2) / 2 + ny * curve;

  const col = flow.color ?? "#38BDF8";

  ctx.save();
  ctx.strokeStyle = col;
  ctx.lineWidth = Math.max(2, unit * 0.042);
  ctx.lineCap = "round";
  if (flow.dashed) {
    ctx.setLineDash([unit * 0.14, unit * 0.1]);
  }

  // Draw curve segment up to e
  const steps = 28;
  const maxStep = Math.max(1, Math.floor(steps * e));
  let endX = x1;
  let endY = y1;
  let prevX = x1;
  let prevY = y1;
  ctx.beginPath();
  for (let i = 0; i <= maxStep; i++) {
    const t = i / steps;
    const inv = 1 - t;
    const px = inv * inv * x1 + 2 * inv * t * cpx + t * t * x2;
    const py = inv * inv * y1 + 2 * inv * t * cpy + t * t * y2;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
    if (i === maxStep - 1) {
      prevX = px;
      prevY = py;
    }
    endX = px;
    endY = py;
  }
  ctx.stroke();
  ctx.setLineDash([]);

  // Arrowhead
  if (e > 0.15) {
    const ang = Math.atan2(endY - prevY, endX - prevX);
    const sz = unit * 0.2;
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.moveTo(endX, endY);
    ctx.lineTo(endX - sz * Math.cos(ang - 0.52), endY - sz * Math.sin(ang - 0.52));
    ctx.lineTo(endX - sz * Math.cos(ang + 0.52), endY - sz * Math.sin(ang + 0.52));
    ctx.closePath();
    ctx.fill();
  }

  if (flow.doubleHead && e > 0.9) {
    const ang = Math.atan2(y1 - cpy, x1 - cpx);
    const sz = unit * 0.2;
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x1 - sz * Math.cos(ang - 0.52), y1 - sz * Math.sin(ang - 0.52));
    ctx.lineTo(x1 - sz * Math.cos(ang + 0.52), y1 - sz * Math.sin(ang + 0.52));
    ctx.closePath();
    ctx.fill();
  }

  // Animated glowing particles moving along flow
  if (flow.particles && p >= 0.85) {
    for (let k = 0; k < 3; k++) {
      const t = ((localTime * 0.75 + k / 3) % 1 + 1) % 1;
      const inv = 1 - t;
      const px = inv * inv * x1 + 2 * inv * t * cpx + t * t * x2;
      const py = inv * inv * y1 + 2 * inv * t * cpy + t * t * y2;
      ctx.save();
      ctx.fillStyle = "#FEF08A";
      ctx.shadowColor = col;
      ctx.shadowBlur = 12;
      ctx.beginPath();
      ctx.arc(px, py, Math.max(3, unit * 0.085), 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  if (flow.label && e > 0.55) {
    const lx = (x1 + x2) / 2 + nx * (curve * 0.6 + unit * 0.28);
    const ly = (y1 + y2) / 2 + ny * (curve * 0.6 + unit * 0.28);
    ctx.fillStyle = "#E2E8F0";
    ctx.font = `600 ${Math.round(unit * 0.2)}px system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(flow.label, lx, ly);
  }

  ctx.restore();
}

function drawWheel(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, angle: number) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.fillStyle = "#1E293B";
  ctx.strokeStyle = "#0F172A";
  ctx.lineWidth = r * 0.28;
  ctx.beginPath();
  ctx.arc(0, 0, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.strokeStyle = "#CBD5E1";
  ctx.lineWidth = Math.max(1.5, r * 0.12);
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.58, 0, Math.PI * 2);
  ctx.stroke();

  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 2;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(Math.cos(a) * r * 0.56, Math.sin(a) * r * 0.56);
    ctx.stroke();
  }
  ctx.fillStyle = "#F8FAFC";
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.18, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawApple(ctx: CanvasRenderingContext2D, u: number, color: string) {
  // Twin lobes
  ctx.fillStyle = color;
  ctx.strokeStyle = "#7F1D1D";
  ctx.lineWidth = Math.max(1.5, u * 0.03);
  ctx.beginPath();
  ctx.arc(-u * 0.14, u * 0.04, u * 0.34, 0, Math.PI * 2);
  ctx.arc(u * 0.14, u * 0.04, u * 0.34, 0, Math.PI * 2);
  ctx.fill();
  // Highlight shine
  ctx.strokeStyle = "rgba(255,255,255,0.45)";
  ctx.lineWidth = Math.max(2, u * 0.06);
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.arc(-u * 0.18, -u * 0.02, u * 0.18, Math.PI * 1.1, Math.PI * 1.55);
  ctx.stroke();
  // Stem
  ctx.strokeStyle = "#78350F";
  ctx.lineWidth = Math.max(2.5, u * 0.065);
  ctx.beginPath();
  ctx.moveTo(0, -u * 0.22);
  ctx.quadraticCurveTo(u * 0.04, -u * 0.42, u * 0.09, -u * 0.48);
  ctx.stroke();
  // Leaf
  ctx.save();
  ctx.translate(u * 0.18, -u * 0.38);
  ctx.rotate(-0.45);
  ctx.fillStyle = "#22C55E";
  ctx.beginPath();
  ctx.ellipse(0, 0, u * 0.19, u * 0.09, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawBanana(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.strokeStyle = color;
  ctx.lineWidth = u * 0.2;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.arc(0, -u * 0.1, u * 0.48, Math.PI * 0.2, Math.PI * 0.9);
  ctx.stroke();
  ctx.strokeStyle = "#78350F";
  ctx.lineWidth = u * 0.12;
  ctx.beginPath();
  ctx.arc(0, -u * 0.1, u * 0.48, Math.PI * 0.16, Math.PI * 0.22);
  ctx.stroke();
}

function drawOrange(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(0, u * 0.04, u * 0.4, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#FDBA74";
  ctx.beginPath();
  ctx.arc(-u * 0.14, -u * 0.08, u * 0.05, 0, Math.PI * 2);
  ctx.arc(u * 0.12, u * 0.12, u * 0.035, 0, Math.PI * 2);
  ctx.fill();
  ctx.save();
  ctx.translate(u * 0.12, -u * 0.38);
  ctx.rotate(-0.4);
  ctx.fillStyle = "#22C55E";
  ctx.beginPath();
  ctx.ellipse(0, 0, u * 0.16, u * 0.08, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawMango(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.save();
  ctx.rotate(-0.28);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.ellipse(0, 0.04 * u, u * 0.33, u * 0.43, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "rgba(253, 224, 71, 0.35)";
  ctx.beginPath();
  ctx.ellipse(-u * 0.1, -u * 0.08, u * 0.14, u * 0.2, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
  ctx.fillStyle = "#22C55E";
  ctx.beginPath();
  ctx.ellipse(u * 0.18, -u * 0.42, u * 0.15, u * 0.08, -0.4, 0, Math.PI * 2);
  ctx.fill();
}

function drawPizza(
  ctx: CanvasRenderingContext2D,
  u: number,
  numerator: number,
  denominator: number,
  t: number,
) {
  const r = u * 0.92;
  const total = Math.max(2, Math.min(12, denominator || 4));
  const num = Math.max(0, Math.min(total, numerator ?? 1));
  const sliceAngle = (Math.PI * 2) / total;

  for (let i = 0; i < total; i++) {
    const start = -Math.PI / 2 + i * sliceAngle;
    const end = start + sliceAngle;
    const mid = (start + end) / 2;
    const isPicked = i < num;
    const pull = isPicked ? Math.min(1, t * 1.2) * u * 0.16 : 0;
    ctx.save();
    ctx.translate(Math.cos(mid) * pull, Math.sin(mid) * pull);
    // Crust
    ctx.fillStyle = isPicked ? "#F59E0B" : "#B45309";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, r, start, end);
    ctx.closePath();
    ctx.fill();
    // Cheese
    ctx.fillStyle = isPicked ? "#FDE047" : "#475569";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, r * 0.84, start, end);
    ctx.closePath();
    ctx.fill();
    // Pepperoni dots on highlighted slices
    if (isPicked) {
      ctx.fillStyle = "#DC2626";
      ctx.beginPath();
      ctx.arc(Math.cos(mid) * r * 0.48, Math.sin(mid) * r * 0.48, r * 0.1, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.strokeStyle = "#0F172A";
    ctx.lineWidth = Math.max(2, u * 0.035);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, r, start, end);
    ctx.closePath();
    ctx.stroke();
    ctx.restore();
  }
}

function drawChocolate(ctx: CanvasRenderingContext2D, u: number, rows: number, cols: number) {
  const rCount = Math.max(1, Math.min(4, rows || 2));
  const cCount = Math.max(2, Math.min(6, cols || 4));
  const w = cCount * u * 0.46;
  const h = rCount * u * 0.46;
  ctx.fillStyle = "#5C2D16";
  ctx.strokeStyle = "#92400E";
  ctx.lineWidth = 3;
  roundRect(ctx, -w / 2, -h / 2, w, h, u * 0.08);
  ctx.fill();
  ctx.stroke();

  const cw = w / cCount;
  const ch = h / rCount;
  for (let r = 0; r < rCount; r++) {
    for (let c = 0; c < cCount; c++) {
      ctx.fillStyle = "#78350F";
      ctx.strokeStyle = "#451A03";
      ctx.lineWidth = 2;
      roundRect(ctx, -w / 2 + c * cw + 4, -h / 2 + r * ch + 4, cw - 8, ch - 8, 4);
      ctx.fill();
      ctx.stroke();
    }
  }
}

function drawCar(ctx: CanvasRenderingContext2D, u: number, color: string, wheelAngle: number) {
  // Chassis
  ctx.fillStyle = color;
  ctx.strokeStyle = "#E2E8F0";
  ctx.lineWidth = Math.max(1.5, u * 0.025);
  roundRect(ctx, -u * 1.15, -u * 0.25, u * 2.3, u * 0.56, u * 0.14);
  ctx.fill();
  ctx.stroke();
  // Cabin
  ctx.beginPath();
  ctx.moveTo(-u * 0.72, -u * 0.25);
  ctx.lineTo(-u * 0.36, -u * 0.74);
  ctx.lineTo(u * 0.52, -u * 0.74);
  ctx.lineTo(u * 0.85, -u * 0.25);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  // Windows
  ctx.fillStyle = "#BAE6FD";
  ctx.beginPath();
  ctx.moveTo(-u * 0.56, -u * 0.29);
  ctx.lineTo(-u * 0.28, -u * 0.64);
  ctx.lineTo(u * 0.44, -u * 0.64);
  ctx.lineTo(u * 0.68, -u * 0.29);
  ctx.closePath();
  ctx.fill();
  // Headlight glow
  ctx.save();
  ctx.fillStyle = "#FEF08A";
  ctx.shadowColor = "#FDE047";
  ctx.shadowBlur = 14;
  ctx.beginPath();
  ctx.arc(u * 1.1, -u * 0.02, u * 0.1, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
  // Wheels
  drawWheel(ctx, -u * 0.68, u * 0.32, u * 0.28, wheelAngle);
  drawWheel(ctx, u * 0.68, u * 0.32, u * 0.28, wheelAngle);
}

function drawBus(ctx: CanvasRenderingContext2D, u: number, color: string, wheelAngle: number) {
  ctx.fillStyle = color;
  roundRect(ctx, -u * 1.4, -u * 0.68, u * 2.8, u * 1.0, u * 0.14);
  ctx.fill();
  ctx.fillStyle = "#BAE6FD";
  for (let i = 0; i < 4; i++) {
    roundRect(ctx, -u * 1.22 + i * u * 0.6, -u * 0.5, u * 0.48, u * 0.38, u * 0.06);
    ctx.fill();
  }
  drawWheel(ctx, -u * 0.85, u * 0.34, u * 0.28, wheelAngle);
  drawWheel(ctx, u * 0.85, u * 0.34, u * 0.28, wheelAngle);
}

function drawBicycle(ctx: CanvasRenderingContext2D, u: number, color: string, wheelAngle: number) {
  drawWheel(ctx, -u * 0.65, u * 0.24, u * 0.36, wheelAngle);
  drawWheel(ctx, u * 0.65, u * 0.24, u * 0.36, wheelAngle);
  ctx.strokeStyle = color;
  ctx.lineWidth = Math.max(3, u * 0.07);
  ctx.beginPath();
  ctx.moveTo(-u * 0.65, u * 0.24);
  ctx.lineTo(-u * 0.05, -u * 0.28);
  ctx.lineTo(u * 0.45, -u * 0.28);
  ctx.lineTo(u * 0.65, u * 0.24);
  ctx.moveTo(-u * 0.05, -u * 0.28);
  ctx.lineTo(u * 0.05, u * 0.24);
  ctx.lineTo(u * 0.45, -u * 0.28);
  ctx.moveTo(-u * 0.65, u * 0.24);
  ctx.lineTo(u * 0.05, u * 0.24);
  ctx.stroke();
}

function drawHuman(
  ctx: CanvasRenderingContext2D,
  u: number,
  color: string,
  walkPhase: number,
  simple = false,
) {
  const swing = Math.sin(walkPhase) * 0.38;
  // Head
  ctx.fillStyle = simple ? color : "#FDE68A";
  ctx.strokeStyle = color;
  ctx.lineWidth = Math.max(2.5, u * 0.05);
  ctx.beginPath();
  ctx.arc(0, -u * 0.72, u * 0.23, 0, Math.PI * 2);
  if (!simple) ctx.fill();
  ctx.stroke();
  // Torso
  ctx.strokeStyle = simple ? color : "#38BDF8";
  ctx.lineWidth = Math.max(4, u * (simple ? 0.06 : 0.14));
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(0, -u * 0.46);
  ctx.lineTo(0, u * 0.18);
  ctx.stroke();
  // Arms
  ctx.strokeStyle = color;
  ctx.lineWidth = Math.max(3, u * 0.07);
  ctx.beginPath();
  ctx.moveTo(0, -u * 0.36);
  ctx.lineTo(-u * 0.36 - swing * u * 0.4, u * 0.05);
  ctx.moveTo(0, -u * 0.36);
  ctx.lineTo(u * 0.36 + swing * u * 0.4, u * 0.05);
  ctx.stroke();
  // Legs
  ctx.strokeStyle = "#E2E8F0";
  ctx.beginPath();
  ctx.moveTo(0, u * 0.18);
  ctx.lineTo(-u * 0.28 + swing * u * 0.5, u * 0.72);
  ctx.moveTo(0, u * 0.18);
  ctx.lineTo(u * 0.28 - swing * u * 0.5, u * 0.72);
  ctx.stroke();
}

function drawHouse(ctx: CanvasRenderingContext2D, u: number, color: string) {
  // Base
  ctx.fillStyle = "#1E293B";
  ctx.strokeStyle = color;
  ctx.lineWidth = Math.max(2.5, u * 0.045);
  roundRect(ctx, -u * 0.62, -u * 0.22, u * 1.24, u * 0.9, u * 0.06);
  ctx.fill();
  ctx.stroke();
  // Roof
  ctx.fillStyle = "#DC2626";
  ctx.strokeStyle = "#FCA5A5";
  ctx.beginPath();
  ctx.moveTo(-u * 0.82, -u * 0.2);
  ctx.lineTo(0, -u * 0.88);
  ctx.lineTo(u * 0.82, -u * 0.2);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  // Door & glowing window
  ctx.fillStyle = "#B45309";
  roundRect(ctx, -u * 0.16, u * 0.14, u * 0.32, u * 0.54, 3);
  ctx.fill();
  ctx.fillStyle = "#FEF08A";
  roundRect(ctx, u * 0.26, u * 0.02, u * 0.24, u * 0.24, 3);
  ctx.fill();
}

function drawTree(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.fillStyle = "#78350F";
  roundRect(ctx, -u * 0.16, u * 0.06, u * 0.32, u * 0.78, 4);
  ctx.fill();
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(0, -u * 0.36, u * 0.52, 0, Math.PI * 2);
  ctx.arc(-u * 0.38, -u * 0.08, u * 0.36, 0, Math.PI * 2);
  ctx.arc(u * 0.38, -u * 0.08, u * 0.36, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#4ADE80";
  ctx.beginPath();
  ctx.arc(-u * 0.15, -u * 0.45, u * 0.2, 0, Math.PI * 2);
  ctx.fill();
}

function drawBasket(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.fillStyle = color;
  ctx.strokeStyle = "#78350F";
  ctx.lineWidth = Math.max(2.5, u * 0.045);
  ctx.beginPath();
  ctx.moveTo(-u * 0.85, -u * 0.15);
  ctx.lineTo(u * 0.85, -u * 0.15);
  ctx.lineTo(u * 0.62, u * 0.52);
  ctx.lineTo(-u * 0.62, u * 0.52);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.strokeStyle = "#FDE68A";
  ctx.lineWidth = Math.max(1.5, u * 0.03);
  ctx.beginPath();
  ctx.moveTo(-u * 0.75, u * 0.12);
  ctx.lineTo(u * 0.75, u * 0.12);
  ctx.moveTo(-u * 0.68, u * 0.34);
  ctx.lineTo(u * 0.68, u * 0.34);
  ctx.stroke();
}

function drawDie(ctx: CanvasRenderingContext2D, u: number, face: number) {
  const f = Math.max(1, Math.min(6, Math.round(face || 5)));
  const s = u * 0.92;
  ctx.fillStyle = "#F8FAFC";
  ctx.strokeStyle = "#94A3B8";
  ctx.lineWidth = 3;
  roundRect(ctx, -s / 2, -s / 2, s, s, u * 0.16);
  ctx.fill();
  ctx.stroke();

  const d = s * 0.25;
  const pips: Record<number, Array<[number, number]>> = {
    1: [[0, 0]],
    2: [[-d, -d], [d, d]],
    3: [[-d, -d], [0, 0], [d, d]],
    4: [[-d, -d], [d, -d], [-d, d], [d, d]],
    5: [[-d, -d], [d, -d], [0, 0], [-d, d], [d, d]],
    6: [[-d, -d], [d, -d], [-d, 0], [d, 0], [-d, d], [d, d]],
  };
  ctx.fillStyle = "#0F172A";
  for (const [px, py] of pips[f]!) {
    ctx.beginPath();
    ctx.arc(px, py, u * 0.085, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawSun(ctx: CanvasRenderingContext2D, u: number, timeSec: number) {
  ctx.save();
  ctx.rotate(timeSec * 0.35);
  ctx.strokeStyle = "#FACC15";
  ctx.lineWidth = Math.max(3, u * 0.07);
  ctx.lineCap = "round";
  for (let i = 0; i < 12; i++) {
    const a = (i * Math.PI * 2) / 12;
    ctx.beginPath();
    ctx.moveTo(Math.cos(a) * u * 0.56, Math.sin(a) * u * 0.56);
    ctx.lineTo(Math.cos(a) * u * 0.82, Math.sin(a) * u * 0.82);
    ctx.stroke();
  }
  ctx.restore();
  ctx.save();
  ctx.fillStyle = "#FDE047";
  ctx.shadowColor = "#FACC15";
  ctx.shadowBlur = 24;
  ctx.beginPath();
  ctx.arc(0, 0, u * 0.44, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawCloud(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.fillStyle = color;
  roundRect(ctx, -u * 0.85, -u * 0.1, u * 1.7, u * 0.44, u * 0.22);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(-u * 0.46, -u * 0.08, u * 0.36, 0, Math.PI * 2);
  ctx.arc(0, -u * 0.26, u * 0.48, 0, Math.PI * 2);
  ctx.arc(u * 0.48, -u * 0.08, u * 0.36, 0, Math.PI * 2);
  ctx.fill();
}

function drawRain(ctx: CanvasRenderingContext2D, u: number, timeSec: number) {
  ctx.strokeStyle = "#60A5FA";
  ctx.lineWidth = Math.max(2.5, u * 0.045);
  ctx.lineCap = "round";
  for (let i = 0; i < 5; i++) {
    const x = (i - 2) * u * 0.36;
    const dropY = (((timeSec * 1.8 + i * 0.27) % 1) * u * 1.35) - u * 0.5;
    ctx.beginPath();
    ctx.moveTo(x, dropY);
    ctx.lineTo(x - u * 0.06, dropY + u * 0.26);
    ctx.stroke();
  }
}

function drawOcean(ctx: CanvasRenderingContext2D, u: number, timeSec: number) {
  const w = u * 12.6;
  const h = u * 1.15;
  ctx.fillStyle = "rgba(14, 165, 233, 0.55)";
  ctx.beginPath();
  ctx.moveTo(-w / 2, h / 2);
  for (let i = 0; i <= 40; i++) {
    const px = -w / 2 + (w * i) / 40;
    const py = -h / 2 + Math.sin(i * 0.55 + timeSec * 2.5) * u * 0.1;
    ctx.lineTo(px, py);
  }
  ctx.lineTo(w / 2, h / 2);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = "#7DD3FC";
  ctx.lineWidth = 3;
  ctx.beginPath();
  for (let i = 0; i <= 40; i++) {
    const px = -w / 2 + (w * i) / 40;
    const py = -h / 2 + Math.sin(i * 0.55 + timeSec * 2.5) * u * 0.1;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.stroke();
}

function drawPlanet(ctx: CanvasRenderingContext2D, u: number, color: string, ring?: boolean) {
  if (ring) {
    ctx.strokeStyle = "rgba(253, 230, 138, 0.75)";
    ctx.lineWidth = u * 0.09;
    ctx.beginPath();
    ctx.ellipse(0, 0, u * 0.72, u * 0.18, -0.25, 0, Math.PI * 2);
    ctx.stroke();
  }
  const g = ctx.createRadialGradient(-u * 0.15, -u * 0.15, u * 0.05, 0, 0, u * 0.44);
  g.addColorStop(0, "#FFFFFF");
  g.addColorStop(0.25, color);
  g.addColorStop(1, "#0F172A");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(0, 0, u * 0.4, 0, Math.PI * 2);
  ctx.fill();
}

function drawAtom(ctx: CanvasRenderingContext2D, u: number, color: string, timeSec: number) {
  const tilts = [0, Math.PI / 3, -Math.PI / 3];
  for (let i = 0; i < 3; i++) {
    ctx.save();
    ctx.rotate(tilts[i]!);
    ctx.strokeStyle = "rgba(148, 163, 184, 0.55)";
    ctx.lineWidth = Math.max(1.5, u * 0.025);
    ctx.beginPath();
    ctx.ellipse(0, 0, u * 0.95, u * 0.34, 0, 0, Math.PI * 2);
    ctx.stroke();
    // Orbiting electron
    const a = timeSec * (2.2 + i * 0.35) + i * 2.1;
    const ex = Math.cos(a) * u * 0.95;
    const ey = Math.sin(a) * u * 0.34;
    ctx.fillStyle = "#38BDF8";
    ctx.shadowColor = "#38BDF8";
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.arc(ex, ey, u * 0.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  ctx.fillStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 14;
  ctx.beginPath();
  ctx.arc(0, 0, u * 0.22, 0, Math.PI * 2);
  ctx.fill();
}

function drawMolecule(ctx: CanvasRenderingContext2D, u: number, kind: "h2o" | "co2" | "o2" = "h2o") {
  ctx.strokeStyle = "#CBD5E1";
  ctx.lineWidth = u * 0.09;
  if (kind === "h2o") {
    ctx.beginPath();
    ctx.moveTo(0, -u * 0.1);
    ctx.lineTo(-u * 0.56, u * 0.38);
    ctx.moveTo(0, -u * 0.1);
    ctx.lineTo(u * 0.56, u * 0.38);
    ctx.stroke();
    ctx.fillStyle = "#EF4444";
    ctx.beginPath();
    ctx.arc(0, -u * 0.1, u * 0.32, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#E2E8F0";
    ctx.beginPath();
    ctx.arc(-u * 0.56, u * 0.38, u * 0.2, 0, Math.PI * 2);
    ctx.arc(u * 0.56, u * 0.38, u * 0.2, 0, Math.PI * 2);
    ctx.fill();
  } else if (kind === "co2") {
    ctx.beginPath();
    ctx.moveTo(-u * 0.65, 0);
    ctx.lineTo(u * 0.65, 0);
    ctx.stroke();
    ctx.fillStyle = "#64748B";
    ctx.beginPath();
    ctx.arc(0, 0, u * 0.26, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#EF4444";
    ctx.beginPath();
    ctx.arc(-u * 0.65, 0, u * 0.24, 0, Math.PI * 2);
    ctx.arc(u * 0.65, 0, u * 0.24, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.beginPath();
    ctx.moveTo(-u * 0.38, 0);
    ctx.lineTo(u * 0.38, 0);
    ctx.stroke();
    ctx.fillStyle = "#38BDF8";
    ctx.beginPath();
    ctx.arc(-u * 0.38, 0, u * 0.26, 0, Math.PI * 2);
    ctx.arc(u * 0.38, 0, u * 0.26, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawBattery(ctx: CanvasRenderingContext2D, u: number) {
  ctx.fillStyle = "#1E293B";
  ctx.strokeStyle = "#94A3B8";
  ctx.lineWidth = 3;
  roundRect(ctx, -u * 0.45, -u * 0.58, u * 0.9, u * 1.16, u * 0.1);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#22C55E";
  roundRect(ctx, -u * 0.38, -u * 0.48, u * 0.76, u * 0.96, u * 0.06);
  ctx.fill();
  ctx.fillStyle = "#CBD5E1";
  roundRect(ctx, -u * 0.18, -u * 0.72, u * 0.36, u * 0.16, 3);
  ctx.fill();
  ctx.fillStyle = "#0F172A";
  ctx.font = `700 ${Math.round(u * 0.34)}px system-ui, sans-serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText("+", 0, -u * 0.18);
  ctx.fillText("−", 0, u * 0.22);
}

function drawBulb(ctx: CanvasRenderingContext2D, u: number, powerOn: boolean, timeSec: number) {
  const pulse = powerOn ? 0.85 + Math.sin(timeSec * 5) * 0.15 : 0;
  ctx.save();
  if (powerOn) {
    ctx.shadowColor = "#FACC15";
    ctx.shadowBlur = 42 * pulse;
    ctx.fillStyle = `rgba(253, 224, 71, ${0.95 * pulse})`;
  } else {
    ctx.fillStyle = "#475569";
  }
  ctx.beginPath();
  ctx.arc(0, -u * 0.16, u * 0.48, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
  ctx.fillStyle = "#94A3B8";
  roundRect(ctx, -u * 0.22, u * 0.28, u * 0.44, u * 0.32, 4);
  ctx.fill();
  ctx.fillStyle = "#64748B";
  roundRect(ctx, -u * 0.15, u * 0.56, u * 0.3, u * 0.14, 4);
  ctx.fill();
}

function drawCpu(ctx: CanvasRenderingContext2D, u: number, color: string, timeSec: number) {
  // Pins
  ctx.strokeStyle = "#CBD5E1";
  ctx.lineWidth = Math.max(2, u * 0.04);
  for (let i = -2; i <= 2; i++) {
    const o = i * u * 0.22;
    ctx.beginPath();
    ctx.moveTo(o, -u * 0.68);
    ctx.lineTo(o, -u * 0.48);
    ctx.moveTo(o, u * 0.48);
    ctx.lineTo(o, u * 0.68);
    ctx.moveTo(-u * 0.68, o);
    ctx.lineTo(-u * 0.48, o);
    ctx.moveTo(u * 0.48, o);
    ctx.lineTo(u * 0.68, o);
    ctx.stroke();
  }
  ctx.fillStyle = "#1E293B";
  ctx.strokeStyle = color;
  ctx.lineWidth = 3.5;
  roundRect(ctx, -u * 0.52, -u * 0.52, u * 1.04, u * 1.04, u * 0.1);
  ctx.fill();
  ctx.stroke();
  const pulse = 0.75 + Math.sin(timeSec * 4) * 0.25;
  ctx.save();
  ctx.fillStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 18 * pulse;
  roundRect(ctx, -u * 0.26, -u * 0.26, u * 0.52, u * 0.52, 6);
  ctx.fill();
  ctx.restore();
}

function drawMonitor(ctx: CanvasRenderingContext2D, u: number, color: string) {
  ctx.fillStyle = "#0F172A";
  ctx.strokeStyle = "#94A3B8";
  ctx.lineWidth = 3.5;
  roundRect(ctx, -u * 0.85, -u * 0.55, u * 1.7, u * 1.05, u * 0.1);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "rgba(56, 189, 248, 0.22)";
  roundRect(ctx, -u * 0.72, -u * 0.42, u * 1.44, u * 0.78, 4);
  ctx.fill();
  ctx.strokeStyle = color;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-u * 0.48, -u * 0.15);
  ctx.lineTo(u * 0.38, -u * 0.15);
  ctx.moveTo(-u * 0.48, u * 0.08);
  ctx.lineTo(u * 0.16, u * 0.08);
  ctx.stroke();
  ctx.fillStyle = "#64748B";
  roundRect(ctx, -u * 0.12, u * 0.5, u * 0.24, u * 0.24, 3);
  ctx.fill();
  roundRect(ctx, -u * 0.42, u * 0.7, u * 0.84, u * 0.1, 4);
  ctx.fill();
}

function drawKeyboard(ctx: CanvasRenderingContext2D, u: number, timeSec: number) {
  ctx.fillStyle = "#1E293B";
  ctx.strokeStyle = "#64748B";
  ctx.lineWidth = 3;
  roundRect(ctx, -u * 0.9, -u * 0.38, u * 1.8, u * 0.76, u * 0.08);
  ctx.fill();
  ctx.stroke();
  const activeKey = Math.floor(timeSec * 4) % 10;
  let k = 0;
  for (let r = 0; r < 2; r++) {
    for (let c = 0; c < 5; c++) {
      ctx.fillStyle = k === activeKey ? "#8B5CF6" : "#334155";
      roundRect(ctx, -u * 0.74 + c * u * 0.31, -u * 0.24 + r * u * 0.26, u * 0.24, u * 0.19, 3);
      ctx.fill();
      k++;
    }
  }
}

function drawMatrix(
  ctx: CanvasRenderingContext2D,
  u: number,
  rows: string[][],
  bracketColor: string,
  highlight: VisualObj["matrixHighlight"],
  highlightIdx: number,
  t: number,
) {
  const nRows = rows.length || 2;
  const nCols = rows[0]?.length || 2;
  const cw = u * 0.82;
  const ch = u * 0.7;
  const w = nCols * cw;
  const h = nRows * ch;
  const sweepIdx = highlightIdx >= 0 ? highlightIdx : Math.floor(t * 0.9) % Math.max(nRows, nCols);

  // Highlight bands
  if (highlight === "row") {
    const r = sweepIdx % nRows;
    ctx.fillStyle = "rgba(56, 189, 248, 0.24)";
    roundRect(ctx, -w / 2, -h / 2 + r * ch + 4, w, ch - 8, 8);
    ctx.fill();
  } else if (highlight === "col") {
    const c = sweepIdx % nCols;
    ctx.fillStyle = "rgba(168, 85, 247, 0.24)";
    roundRect(ctx, -w / 2 + c * cw + 4, -h / 2, cw - 8, h, 8);
    ctx.fill();
  } else if (highlight === "diag") {
    for (let i = 0; i < Math.min(nRows, nCols); i++) {
      ctx.fillStyle = "rgba(234, 179, 8, 0.28)";
      roundRect(ctx, -w / 2 + i * cw + 5, -h / 2 + i * ch + 5, cw - 10, ch - 10, 8);
      ctx.fill();
    }
  }

  // Entries
  ctx.fillStyle = "#F8FAFC";
  ctx.font = `700 ${Math.round(u * 0.34)}px "Cambria Math", system-ui, monospace`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (let r = 0; r < nRows; r++) {
    for (let c = 0; c < nCols; c++) {
      const val = rows[r]?.[c] ?? "0";
      ctx.fillText(val, -w / 2 + (c + 0.5) * cw, -h / 2 + (r + 0.5) * ch);
    }
  }

  // Square brackets
  const bLen = u * 0.2;
  ctx.strokeStyle = bracketColor;
  ctx.lineWidth = Math.max(3, u * 0.055);
  ctx.lineCap = "round";
  ctx.beginPath();
  // Left bracket
  ctx.moveTo(-w / 2 - u * 0.04 + bLen, -h / 2);
  ctx.lineTo(-w / 2 - u * 0.04, -h / 2);
  ctx.lineTo(-w / 2 - u * 0.04, h / 2);
  ctx.lineTo(-w / 2 - u * 0.04 + bLen, h / 2);
  // Right bracket
  ctx.moveTo(w / 2 + u * 0.04 - bLen, -h / 2);
  ctx.lineTo(w / 2 + u * 0.04, -h / 2);
  ctx.lineTo(w / 2 + u * 0.04, h / 2);
  ctx.lineTo(w / 2 + u * 0.04 - bLen, h / 2);
  ctx.stroke();
}

function drawBarChart(
  ctx: CanvasRenderingContext2D,
  u: number,
  values: Array<{ label: string; value: number; color: string }>,
  p: number,
) {
  const items = values.length > 0 ? values : [
    { label: "A", value: 4, color: "#38BDF8" },
    { label: "B", value: 7, color: "#8B5CF6" },
    { label: "C", value: 5, color: "#10B981" },
  ];
  const maxV = Math.max(...items.map((x) => x.value), 1);
  const w = u * 5.2;
  const h = u * 3.0;
  ctx.strokeStyle = "#64748B";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-w / 2, -h / 2);
  ctx.lineTo(-w / 2, h / 2);
  ctx.lineTo(w / 2, h / 2);
  ctx.stroke();

  const bw = (w * 0.72) / items.length;
  const gap = (w * 0.28) / (items.length + 1);
  items.forEach((it, idx) => {
    const bh = ((it.value / maxV) * (h * 0.84)) * easeOutCubic(p);
    const bx = -w / 2 + gap + idx * (bw + gap);
    ctx.fillStyle = it.color;
    roundRect(ctx, bx, h / 2 - bh, bw, bh, 6);
    ctx.fill();
    ctx.fillStyle = "#F8FAFC";
    ctx.font = `600 ${Math.round(u * 0.22)}px system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.fillText(String(it.value), bx + bw / 2, h / 2 - bh - u * 0.16);
    ctx.fillStyle = "#CBD5E1";
    ctx.fillText(it.label, bx + bw / 2, h / 2 + u * 0.26);
  });
}

function drawPieChart(
  ctx: CanvasRenderingContext2D,
  u: number,
  values: Array<{ label: string; value: number; color: string }>,
  p: number,
) {
  const items = values.length > 0 ? values : [
    { label: "Apple", value: 40, color: "#EF4444" },
    { label: "Banana", value: 30, color: "#FACC15" },
    { label: "Orange", value: 30, color: "#F97316" },
  ];
  const total = items.reduce((s, x) => s + x.value, 0) || 1;
  const r = u * 1.45;
  let ang = -Math.PI / 2;
  const sweepMax = Math.PI * 2 * easeOutCubic(p);
  let swept = 0;

  for (const it of items) {
    const slice = Math.min((it.value / total) * Math.PI * 2, Math.max(0, sweepMax - swept));
    if (slice <= 0.01) continue;
    ctx.fillStyle = it.color;
    ctx.strokeStyle = "#0F172A";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, r, ang, ang + slice);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (p > 0.65) {
      const mid = ang + slice / 2;
      ctx.fillStyle = "#F8FAFC";
      ctx.font = `700 ${Math.round(u * 0.2)}px system-ui, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(it.label, Math.cos(mid) * r * 0.62, Math.sin(mid) * r * 0.62);
    }
    ang += slice;
    swept += slice;
  }
}

function drawAreaGrid(ctx: CanvasRenderingContext2D, u: number, rows: number, cols: number, p: number) {
  const rCount = Math.max(2, Math.min(5, rows || 3));
  const cCount = Math.max(2, Math.min(6, cols || 4));
  const cell = u * 0.66;
  const w = cCount * cell;
  const h = rCount * cell;
  const totalCells = rCount * cCount;
  const filled = Math.ceil(totalCells * Math.min(1, p * 1.25));

  let idx = 0;
  for (let r = 0; r < rCount; r++) {
    for (let c = 0; c < cCount; c++) {
      ctx.fillStyle = idx < filled ? "rgba(56, 189, 248, 0.35)" : "rgba(30, 41, 59, 0.45)";
      ctx.strokeStyle = "#38BDF8";
      ctx.lineWidth = 2;
      ctx.fillRect(-w / 2 + c * cell, -h / 2 + r * cell, cell, cell);
      ctx.strokeRect(-w / 2 + c * cell, -h / 2 + r * cell, cell, cell);
      idx++;
    }
  }
  ctx.strokeStyle = "#F59E0B";
  ctx.lineWidth = 4;
  ctx.strokeRect(-w / 2, -h / 2, w, h);
}

function drawPythagoras(ctx: CanvasRenderingContext2D, u: number, p: number) {
  const a = u * 1.35; // vertical leg
  const b = u * 1.8; // horizontal leg
  const ox = -b * 0.35;
  const oy = a * 0.45;
  // Triangle
  ctx.fillStyle = "rgba(139, 92, 246, 0.25)";
  ctx.strokeStyle = "#F8FAFC";
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(ox, oy);
  ctx.lineTo(ox + b, oy);
  ctx.lineTo(ox, oy - a);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Right angle marker
  ctx.strokeRect(ox, oy - u * 0.26, u * 0.26, u * 0.26);

  const grow = easeOutCubic(p);
  // Square on b (bottom)
  ctx.fillStyle = "rgba(56, 189, 248, 0.28)";
  ctx.strokeStyle = "#38BDF8";
  ctx.fillRect(ox, oy, b, b * grow * 0.6);
  ctx.strokeRect(ox, oy, b, b * grow * 0.6);
  // Square on a (left)
  ctx.fillStyle = "rgba(16, 185, 129, 0.28)";
  ctx.strokeStyle = "#10B981";
  ctx.fillRect(ox - a * grow * 0.72, oy - a, a * grow * 0.72, a);
  ctx.strokeRect(ox - a * grow * 0.72, oy - a, a * grow * 0.72, a);

  ctx.fillStyle = "#F8FAFC";
  ctx.font = `700 ${Math.round(u * 0.28)}px "Cambria Math", serif`;
  ctx.textAlign = "center";
  ctx.fillText("a²", ox - a * 0.36, oy - a * 0.5);
  ctx.fillText("b²", ox + b * 0.5, oy + b * 0.32);
  ctx.fillStyle = "#FDE047";
  ctx.fillText("c", ox + b * 0.58, oy - a * 0.58);
}

function drawNumberLine(ctx: CanvasRenderingContext2D, u: number, from: number, to: number, p: number) {
  const w = u * 8.4;
  ctx.strokeStyle = "#94A3B8";
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(-w / 2, 0);
  ctx.lineTo(w / 2, 0);
  ctx.stroke();

  const minN = 0;
  const maxN = 10;
  for (let i = minN; i <= maxN; i++) {
    const px = -w / 2 + ((i - minN) / (maxN - minN)) * w;
    ctx.beginPath();
    ctx.moveTo(px, -u * 0.14);
    ctx.lineTo(px, u * 0.14);
    ctx.stroke();
    ctx.fillStyle = "#CBD5E1";
    ctx.font = `600 ${Math.round(u * 0.2)}px system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.fillText(String(i), px, u * 0.36);
  }

  const fx = -w / 2 + ((from - minN) / (maxN - minN)) * w;
  const tx = -w / 2 + ((to - minN) / (maxN - minN)) * w;
  const curX = fx + (tx - fx) * easeInOutCubic(p);
  const arcY = -Math.sin(p * Math.PI) * u * 1.1;

  ctx.strokeStyle = "#8B5CF6";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(fx, 0);
  ctx.quadraticCurveTo((fx + curX) / 2, -u * 1.35 * p, curX, arcY * 0.05);
  ctx.stroke();

  ctx.fillStyle = "#F59E0B";
  ctx.beginPath();
  ctx.arc(curX, arcY * 0.05, u * 0.16, 0, Math.PI * 2);
  ctx.fill();
}

export function drawVisualObj(
  ctx: CanvasRenderingContext2D,
  obj: VisualObj,
  localTime: number,
  cx: number,
  cy: number,
  unit: number,
) {
  if (localTime < obj.appearAt) return;
  const appearDur = Math.max(0.15, obj.appearDuration ?? 0.55);
  const ap = Math.min(1, (localTime - obj.appearAt) / appearDur);
  const ae = easeOutCubic(ap);

  // Base coordinates + motion
  let mx = obj.x;
  let my = obj.y;
  let rot = 0;
  let extraScale = 1;
  let walkPhase = 0;
  let wheelAngle = 0;

  if (obj.motion && obj.motion !== "none") {
    const mStart = obj.motionStart ?? obj.appearAt;
    if (localTime >= mStart) {
      const mt = localTime - mStart;
      const mDur = Math.max(0.3, obj.motionDuration ?? 2.2);
      const mp = Math.min(1, mt / mDur);
      const me = easeInOutCubic(mp);
      const dist = obj.motionDist ?? 2.2;

      switch (obj.motion) {
        case "move_right":
          mx += dist * me;
          wheelAngle = dist * me * 3.2;
          break;
        case "move_left":
          mx -= dist * me;
          wheelAngle = -dist * me * 3.2;
          break;
        case "move_up":
          my += dist * me;
          break;
        case "move_down":
          my -= dist * me;
          break;
        case "slide_to":
          mx = obj.x + ((obj.toX ?? obj.x) - obj.x) * me;
          my = obj.y + ((obj.toY ?? obj.y) - obj.y) * me;
          break;
        case "bounce":
          my += Math.abs(Math.sin(mt * 4.2)) * 0.72;
          break;
        case "fall": {
          // Accelerating drop + dampened bounce
          if (mp < 0.65) {
            const fp = mp / 0.65;
            my -= dist * fp * fp;
          } else {
            const bp = (mp - 0.65) / 0.35;
            my = obj.y - dist + Math.sin(bp * Math.PI) * 0.75;
          }
          break;
        }
        case "orbit": {
          const r = obj.orbitRadius ?? 2.2;
          const spd = obj.orbitSpeed ?? 1.0;
          const ph = obj.orbitPhase ?? 0;
          mx = Math.cos(mt * spd + ph) * r;
          my = Math.sin(mt * spd + ph) * r * 0.72;
          break;
        }
        case "spin":
          rot = mt * 2.2;
          break;
        case "pulse":
          extraScale = 1 + Math.sin(mt * 4) * 0.08;
          break;
        case "walk":
          mx += dist * me;
          walkPhase = mt * 8;
          break;
      }
    }
  }

  const px = cx + mx * unit;
  const py = cy - my * unit;
  const u = unit * (obj.scale ?? 1) * extraScale;
  const col = obj.color ?? "#38BDF8";

  ctx.save();
  ctx.globalAlpha = ae;
  ctx.translate(px, py);
  ctx.rotate(rot);

  // Subtle pop-in scaling
  const pop = 0.72 + ae * 0.28;
  ctx.scale(pop, pop);

  if (obj.glowAt !== undefined && localTime >= obj.glowAt) {
    ctx.shadowColor = obj.accentColor ?? col;
    ctx.shadowBlur = 22 + Math.sin(localTime * 5) * 6;
  }

  switch (obj.kind) {
    case "apple":
      drawApple(ctx, u, obj.color ?? "#EF4444");
      break;
    case "banana":
      drawBanana(ctx, u, obj.color ?? "#FACC15");
      break;
    case "orange":
      drawOrange(ctx, u, obj.color ?? "#F97316");
      break;
    case "mango":
      drawMango(ctx, u, obj.color ?? "#F59E0B");
      break;
    case "pizza":
      drawPizza(ctx, u, obj.value ?? 1, obj.total ?? 4, localTime - obj.appearAt);
      break;
    case "chocolate":
      drawChocolate(ctx, u, obj.rows ?? 2, obj.cols ?? 4);
      break;
    case "car":
      drawCar(ctx, u, obj.color ?? "#3B82F6", wheelAngle || localTime * 3);
      break;
    case "bus":
      drawBus(ctx, u, obj.color ?? "#F59E0B", wheelAngle || localTime * 2.5);
      break;
    case "bicycle":
      drawBicycle(ctx, u, obj.color ?? "#10B981", wheelAngle || localTime * 3.5);
      break;
    case "human":
      drawHuman(ctx, u, obj.color ?? "#F8FAFC", walkPhase || localTime * 2.2, false);
      break;
    case "stickman":
      drawHuman(ctx, u, obj.color ?? "#F8FAFC", walkPhase || localTime * 2.2, true);
      break;
    case "house":
      drawHouse(ctx, u, obj.color ?? "#60A5FA");
      break;
    case "tree":
      drawTree(ctx, u, obj.color ?? "#22C55E");
      break;
    case "basket":
      drawBasket(ctx, u, obj.color ?? "#D97706");
      break;
    case "box":
      ctx.fillStyle = obj.color ?? "#D97706";
      ctx.strokeStyle = "#92400E";
      ctx.lineWidth = 3;
      roundRect(ctx, -u * 0.55, -u * 0.55, u * 1.1, u * 1.1, 6);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = "#FDE68A";
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(-u * 0.55, 0);
      ctx.lineTo(u * 0.55, 0);
      ctx.stroke();
      break;
    case "ball": {
      const g = ctx.createRadialGradient(-u * 0.14, -u * 0.14, u * 0.04, 0, 0, u * 0.42);
      g.addColorStop(0, "#FFFFFF");
      g.addColorStop(0.3, col);
      g.addColorStop(1, "#0F172A");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(0, 0, u * 0.4, 0, Math.PI * 2);
      ctx.fill();
      break;
    }
    case "book":
      ctx.fillStyle = obj.color ?? "#8B5CF6";
      ctx.strokeStyle = "#E2E8F0";
      ctx.lineWidth = 2;
      roundRect(ctx, -u * 0.42, -u * 0.52, u * 0.84, u * 1.04, 6);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#4C1D95";
      ctx.fillRect(-u * 0.42, -u * 0.52, u * 0.16, u * 1.04);
      break;
    case "die":
      drawDie(ctx, u, obj.value ?? Math.floor(localTime * 2) % 6 + 1);
      break;
    case "sun":
      drawSun(ctx, u, localTime);
      break;
    case "cloud":
      drawCloud(ctx, u, obj.color ?? "#E2E8F0");
      break;
    case "rain":
      drawRain(ctx, u, localTime);
      break;
    case "planet":
      drawPlanet(ctx, u, col, obj.ring);
      break;
    case "ocean":
      drawOcean(ctx, u, localTime);
      break;
    case "atom":
      drawAtom(ctx, u, obj.color ?? "#EF4444", localTime);
      break;
    case "molecule":
      drawMolecule(ctx, u, obj.moleculeKind ?? "h2o");
      break;
    case "battery":
      drawBattery(ctx, u);
      break;
    case "bulb":
      drawBulb(ctx, u, obj.powerOn !== false, localTime);
      break;
    case "keyboard":
      drawKeyboard(ctx, u, localTime);
      break;
    case "cpu":
      drawCpu(ctx, u, obj.color ?? "#8B5CF6", localTime);
      break;
    case "monitor":
      drawMonitor(ctx, u, col);
      break;
    case "matrix":
      drawMatrix(
        ctx,
        u,
        obj.matrixRows ?? [
          ["1", "2"],
          ["3", "4"],
        ],
        col,
        obj.matrixHighlight ?? "none",
        obj.matrixHighlightIndex ?? -1,
        localTime - obj.appearAt,
      );
      break;
    case "bar_chart":
      drawBarChart(ctx, u, obj.chartValues ?? [], ap);
      break;
    case "pie_chart":
      drawPieChart(ctx, u, obj.chartValues ?? [], ap);
      break;
    case "area_grid":
      drawAreaGrid(ctx, u, obj.rows ?? 3, obj.cols ?? 4, (localTime - obj.appearAt) / 2.2);
      break;
    case "axes_graph": {
      const gw = u * 5.6;
      const gh = u * 3.1;
      ctx.strokeStyle = "#94A3B8";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(-gw / 2, 0);
      ctx.lineTo(gw / 2, 0);
      ctx.moveTo(0, -gh / 2);
      ctx.lineTo(0, gh / 2);
      ctx.stroke();

      ctx.strokeStyle = col;
      ctx.lineWidth = 4;
      ctx.beginPath();
      const expr = obj.expression ?? "x^2 * 0.25";
      const gp = Math.min(1, (localTime - obj.appearAt) / 2.2);
      const steps = 100;
      const maxS = Math.max(2, Math.floor(steps * gp));
      let started = false;
      let dotX = 0;
      let dotY = 0;
      for (let i = 0; i <= maxS; i++) {
        const xv = -4 + (8 * i) / steps;
        const yv = safeEvalMath(expr, xv);
        if (!Number.isFinite(yv)) {
          started = false;
          continue;
        }
        const px2 = (xv / 8) * gw;
        const py2 = -(yv / 6) * gh;
        if (Math.abs(py2) > gh * 0.6) {
          started = false;
          continue;
        }
        if (!started) {
          ctx.moveTo(px2, py2);
          started = true;
        } else {
          ctx.lineTo(px2, py2);
        }
        dotX = px2;
        dotY = py2;
      }
      ctx.stroke();
      if (started) {
        ctx.fillStyle = "#FDE047";
        ctx.beginPath();
        ctx.arc(dotX, dotY, u * 0.12, 0, Math.PI * 2);
        ctx.fill();
      }
      break;
    }
    case "number_line":
      drawNumberLine(
        ctx,
        u,
        obj.hopFrom ?? 2,
        obj.hopTo ?? 6,
        Math.min(1, Math.max(0, (localTime - obj.appearAt - 0.3) / 1.8)),
      );
      break;
    case "triangle_pythagoras":
      drawPythagoras(ctx, u, (localTime - obj.appearAt) / 1.8);
      break;
    case "road":
      ctx.strokeStyle = "#64748B";
      ctx.lineWidth = Math.max(4, u * 0.14);
      ctx.beginPath();
      ctx.moveTo(-u * 6.2, 0);
      ctx.lineTo(u * 6.2, 0);
      ctx.stroke();
      ctx.strokeStyle = "#FACC15";
      ctx.lineWidth = 3;
      ctx.setLineDash([u * 0.45, u * 0.35]);
      ctx.beginPath();
      ctx.moveTo(-u * 6.2, 0);
      ctx.lineTo(u * 6.2, 0);
      ctx.stroke();
      ctx.setLineDash([]);
      break;
    case "node": {
      const g = ctx.createRadialGradient(-u * 0.15, -u * 0.15, u * 0.05, 0, 0, u * 0.65);
      g.addColorStop(0, "#FFFFFF");
      g.addColorStop(0.28, col);
      g.addColorStop(1, "#0F172A");
      ctx.fillStyle = g;
      ctx.strokeStyle = col;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(0, 0, u * 0.62, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      break;
    }
    case "circle":
      ctx.fillStyle = `${col}33`;
      ctx.strokeStyle = col;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(0, 0, u * 0.72, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      break;
    case "square":
      ctx.fillStyle = `${col}33`;
      ctx.strokeStyle = col;
      ctx.lineWidth = 4;
      roundRect(ctx, -u * 0.65, -u * 0.65, u * 1.3, u * 1.3, 6);
      ctx.fill();
      ctx.stroke();
      break;
    case "rectangle":
      ctx.fillStyle = `${col}33`;
      ctx.strokeStyle = col;
      ctx.lineWidth = 4;
      roundRect(ctx, -u * 1.0, -u * 0.58, u * 2.0, u * 1.16, 6);
      ctx.fill();
      ctx.stroke();
      break;
    case "triangle":
      ctx.fillStyle = `${col}33`;
      ctx.strokeStyle = col;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(0, -u * 0.72);
      ctx.lineTo(u * 0.82, u * 0.58);
      ctx.lineTo(-u * 0.82, u * 0.58);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      break;
    case "equation":
      ctx.fillStyle = col;
      ctx.font = `700 ${Math.round(u * 0.44)}px "Cambria Math", Georgia, serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(obj.text ?? "", 0, 0);
      break;
    case "badge": {
      const bText = obj.text ?? "";
      ctx.font = `700 ${Math.round(u * 0.26)}px system-ui, sans-serif`;
      const bw = Math.max(u * 1.4, ctx.measureText(bText).width + u * 0.56);
      const bh = u * 0.56;
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = col;
      ctx.lineWidth = 3;
      roundRect(ctx, -bw / 2, -bh / 2, bw, bh, bh * 0.34);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#0F172A";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(bText, 0, 0);
      break;
    }
    case "rect_box": {
      const rw = (obj.boxW ?? 2.0) * u;
      const rh = (obj.boxH ?? 1.4) * u;
      ctx.save();
      ctx.globalAlpha = obj.fillOpacity ?? 0.9;
      ctx.fillStyle = col;
      roundRect(ctx, -rw / 2, -rh / 2, rw, rh, 6);
      ctx.fill();
      ctx.restore();
      ctx.strokeStyle = "#0F172A";
      ctx.lineWidth = 2.6;
      roundRect(ctx, -rw / 2, -rh / 2, rw, rh, 6);
      ctx.stroke();
      if (obj.text) {
        const lines = obj.text.split("\n");
        const fs = Math.round(Math.max(12, Math.min(u * 0.36, rw / Math.max(3, obj.text.length * 0.55))));
        ctx.fillStyle = "#FFFFFF";
        ctx.font = `700 ${fs}px system-ui, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const lineH = fs * 1.22;
        const startY = -((lines.length - 1) * lineH) / 2;
        lines.forEach((ln, idx) => ctx.fillText(ln, 0, startY + idx * lineH));
      }
      break;
    }
    case "card": {
      const cw = (obj.boxW ?? 4.8) * u;
      const ch = (obj.boxH ?? 1.05) * u;
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = col;
      ctx.lineWidth = 2.6;
      roundRect(ctx, -cw / 2, -ch / 2, cw, ch, 12);
      ctx.fill();
      ctx.stroke();
      // Accent dot on left
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.arc(-cw / 2 + u * 0.32, 0, u * 0.11, 0, Math.PI * 2);
      ctx.fill();
      const raw = obj.text ?? "";
      const fs = Math.round(Math.max(12, u * 0.22));
      ctx.font = `600 ${fs}px system-ui, sans-serif`;
      ctx.fillStyle = "#0F172A";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const maxTextW = cw - u * 0.86;
      const words = raw.split(/\s+/);
      const lines: string[] = [];
      let cur = "";
      for (const word of words) {
        const next = cur ? `${cur} ${word}` : word;
        if (ctx.measureText(next).width > maxTextW && cur) {
          lines.push(cur);
          cur = word;
          if (lines.length === 2) break;
        } else {
          cur = next;
        }
      }
      if (lines.length < 2 && cur) lines.push(cur);
      const lineH = fs * 1.28;
      const startY = -((lines.length - 1) * lineH) / 2;
      lines.forEach((ln, idx) => ctx.fillText(ln, -cw / 2 + u * 0.56, startY + idx * lineH));
      break;
    }
  }

  // Short label (high-contrast ink on light canvas)
  if (obj.label) {
    ctx.shadowBlur = 0;
    ctx.fillStyle = obj.color && obj.kind === "equation" ? obj.color : "#0F172A";
    ctx.font = `700 ${Math.round(Math.max(12, unit * 0.22))}px system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const ly =
      obj.labelPos === "top"
        ? -u * 0.95
        : obj.labelPos === "center"
          ? 0
          : obj.kind === "matrix"
            ? u * 1.15
            : obj.kind === "bar_chart" || obj.kind === "pie_chart" || obj.kind === "axes_graph"
              ? u * 1.95
              : obj.kind === "rect_box"
                ? ((obj.boxH ?? 1.4) * u) / 2 + u * 0.28
                : u * 0.92;
    ctx.fillText(obj.label, 0, ly);
  }

  ctx.restore();
}
