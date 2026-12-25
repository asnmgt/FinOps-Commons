// Drawings and small behaviors for the FinOps Commons home page. No dependencies.
const WORDS = ['grant applications', 'budgets', 'funder reports', 'the audit', 'taxes', 'compliance'];
const LABELS = ['Grant application', 'Budget', 'Funder report', 'Audit', 'Taxes', 'Compliance'];
const RINGS = [0.45, 0.556, 0.662, 0.768, 0.874, 0.98], SPOTS = [-80, 160, 12, 118, 55, -152];
const HUES = ['#E8622C', '#0FA39B', '#F2A93B', '#3D7DE0', '#E5487A', '#7A5AE0'];
const TAU = Math.PI * 2;
const hash = (a, b, c) => { const s = Math.sin(a * 127.1 + b * 311.7 + (c || 0) * 74.7) * 43758.5453; return s - Math.floor(s); };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const dot = (g, x, y, r, col) => { g.fillStyle = col; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
const segDist = (x, y, a, b, c, d) => { const k = clamp(((x - a) * (c - a) + (y - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1); return Math.hypot(x - a - k * (c - a), y - b - k * (d - b)); };
// One page with a check mark: 2 = check, 1 = text, 0.25 = paper, 0 = outside
const page = (x, y) => {
  if (Math.abs(x) > 0.6 || Math.abs(y) > 0.8 || x - y > 1.12) return 0;
  if (Math.min(segDist(x, y, -0.32, 0.26, -0.08, 0.5), segDist(x, y, -0.08, 0.5, 0.36, -0.04)) < 0.1) return 2;
  if (x > -0.44 && ((Math.abs(y + 0.52) < 0.06 && x < 0.08) || (Math.abs(y + 0.26) < 0.06 && x < 0.34))) return 1;
  return 0.25;
};
function core(g, cx, cy, r, dark) {
  dot(g, cx, cy, r, dark ? '#0B7A75' : '#10161F');
  const s = r * 0.8, gap = Math.max(3.2, r / 15);
  for (let y = -s; y <= s; y += gap) for (let x = -s; x <= s; x += gap) {
    const a = page(x / s, y / s); if (!a) continue;
    dot(g, cx + x, cy + y, gap * (a === 2 ? 0.5 : a === 1 ? 0.42 : 0.17), a === 2 ? '#FFC876' : '#FFFFFF');
  }
}
// The page's main picture: one packet, six uses around it
function ripple(g, W, H, t, focus, o) {
  const cx = W / 2, cy = H / 2, R = Math.min(W * 0.46, H * 0.485), base = o.dark ? '#FFFFFF' : '#1C2430';
  if (o.stray) for (let i = 0; i < (W < 600 ? 34 : 110); i++) {
    const p = (hash(i, 1) + t * (0.02 + 0.025 * hash(i, 2))) % 1, side = i % 2 ? 1 : -1;
    const x0 = cx + side * W * (0.3 + 0.22 * hash(i, 3)), y0 = H * (0.04 + 0.92 * hash(i, 4)), e = p * p * (3 - 2 * p);
    g.globalAlpha = Math.min(1, p * 6, (1 - p) * 5);
    dot(g, x0 + (cx + side * R * 0.3 - x0) * e, y0 + (cy + (hash(i, 6) - 0.5) * R * 0.3 - y0) * e, 1.4 + 2 * hash(i, 8), hash(i, 7) < 0.55 ? HUES[i % 6] : base);
  }
  for (let j = 0.36; j < 1; j += 0.0425) {
    const n = Math.round(TAU * R * j / 9);
    g.globalAlpha = o.dark ? 0.3 : 0.26;
    for (let i = 0; i < n; i++) { const a = i / n * TAU; dot(g, cx + Math.cos(a) * R * j, cy + Math.sin(a) * R * j, 0.9, base); }
  }
  g.globalAlpha = 1;
  RINGS.forEach((q, k) => {
    const f = focus[k], step = R > 170 ? 5.6 : 4.6;
    for (let row = 0; row < 2; row++) {
      const r = R * q + (row - 0.5) * step - (k === RINGS.length - 1 ? step / 2 : 0), n = Math.round(TAU * r / (step * 1.25)), turn = t * 0.035 * (k % 2 ? -1 : 1);
      for (let i = 0; i < n; i++) {
        const a = i / n * TAU + turn, h = hash(i, row + 2, k), wave = 0.5 + 0.5 * Math.sin(r * 0.045 - t * 1.7 + Math.sin(a * 3 + k) * 0.8);
        const size = step * (0.2 + 0.14 * wave + 0.2 * f) ;
        const hot = h < 0.13;
        g.globalAlpha = hot ? 1 : 0.62 + 0.38 * Math.max(f, wave * 0.5);
        dot(g, cx + Math.cos(a) * r, cy + Math.sin(a) * r, hot ? size * 1.15 : size, hot ? HUES[Math.floor(h * 46) % 6] : f > 0.5 ? (o.dark ? '#FFC876' : '#0B7A75') : base);
      }
    }
  });
  g.globalAlpha = 1;
  core(g, cx, cy, R * 0.31, o.dark);
  g.font = "bold " + (W < 320 ? 11 : W < 600 ? 14 : 15) + "px Arial, Helvetica, sans-serif"; g.textAlign = 'center'; g.textBaseline = 'middle';
  LABELS.forEach((s, k) => {
    const a = SPOTS[k] * Math.PI / 180, w = g.measureText(s).width + (W < 320 ? 14 : 24), h = 29, on = focus[k] > 0.5;
    const x = clamp(cx + Math.cos(a) * R * RINGS[k], w / 2 + 2, W - w / 2 - 2), y = cy + Math.sin(a) * R * RINGS[k];
    g.fillStyle = on ? (o.dark ? '#FFC876' : '#0B7A75') : '#FFFFFF'; g.strokeStyle = on ? g.fillStyle : '#1C2430'; g.lineWidth = 1;
    g.beginPath(); g.roundRect(x - w / 2, y - h / 2, w, h, h / 2); g.fill(); g.stroke();
    g.fillStyle = on && !o.dark ? '#FFFFFF' : '#1C2430'; g.fillText(s, x, y + 1);
  });
}
function halftone(g, W, H, t, shape) {
  const gap = 5, S = Math.min(W, H) * 0.45;
  for (let y = gap; y < H; y += gap) for (let x = gap / 2; x < W; x += gap) {
    const a = shape((x - W / 2) / S, (y - H / 2) / S, t), q = hash(Math.round(x / gap), Math.round(y / gap), 9);
    const hot = a > 0.6 && a < 1.5 && q < 0.1;
    dot(g, x, y, a > 0.05 ? gap * (hot ? 0.48 : 0.12 + 0.32 * Math.min(a, 1)) : 0.5, hot ? HUES[Math.floor(q * 60) % 6] : a > 1.5 ? '#FFC876' : a > 0.05 ? '#F1EEE6' : '#2A3340');
  }
}
const halo = (d, t) => { for (let k = 0; k < 3; k++) { if (Math.abs(d - 0.74 - k * 0.115) < 0.024) return 0.42 + 0.5 * Math.max(0, Math.sin(t * 1.1 - k * 1.1)); } return 0; };
const book = (x, y, t) => {
  const d = Math.hypot(x, y); if (d > 0.7) return halo(d, t);
  const ax = Math.abs(x) / 0.58; if (ax > 1 || ax < 0.05) return 0;
  const v = (y / 0.58 + 0.24 * Math.sin(Math.pow(ax, 0.7) * Math.PI) - 0.1 * ax) / 0.68; if (v < -1 || v > 1) return 0;
  if (v > 0.88 || ax > 0.92) return 1;
  if (ax < 0.2 || ax > 0.8 || v < -0.72 || v > 0.7) return 0.25;
  const r = (v + 0.72) * 2.9; return r - Math.floor(r) < 0.42 ? 1 : 0.25;
};
const packet = (x, y, t) => { const d = Math.hypot(x, y); return d > 0.7 ? halo(d, t) : page(x / 0.68, y / 0.68); };
const group = (x, y, t) => {
  const d = Math.hypot(x, y); if (d < 0.17) return 2;
  let a = 0;
  for (let k = 0; k < 3; k++) {
    const r = 0.4 + k * 0.24, n = 3 + k * 2;
    if (Math.abs(d - r) < 0.018) a = Math.max(a, 0.4);
    for (let i = 0; i < n; i++) {
      const w = i / n * TAU + k * 0.7 + t * 0.09 * (k % 2 ? -1 : 1), e = Math.hypot(x - Math.cos(w) * r, y - Math.sin(w) * r);
      if (e < 0.085) return 1; if (e < 0.13) a = -1;
    }
    if (a < 0) return 0;
  }
  return a;
};
const SIX = ['#0B7A75', '#C9471A', '#2F62B8', '#7A5AE0', '#B5397F', '#8A5F00'];
// The six steps: the same rings, from loose dots to a packet everyone can use
function stepDraw(g, W, H, k) {
  const last = k >= 5 ? 10 : 8, R = H / 2 - 3, sp = R / (last + 0.4), cx = k === 6 ? R + 3 : W / 2, cy = H / 2;
  for (let j = 0; j <= last; j++) {
    const n = j ? Math.round(TAU * j) : 1;
    for (let i = 0; i < n; i++) {
      const a = i / n * TAU - Math.PI / 2, q = hash(i, j, 3); let ux = Math.cos(a) * j, uy = Math.sin(a) * j;
      if (k === 0) { dot(g, 4 + hash(i, j, 1) * (W - 8), 4 + hash(i, j, 2) * (H - 8), sp * (0.16 + 0.26 * q), q < 0.42 ? HUES[Math.floor(q * 60) % 6] : '#1C2430'); continue; }
      if (k === 1) { ux += (hash(i, j, 1) - 0.5) * 1.3; uy += (hash(i, j, 2) - 0.5) * 1.3; dot(g, cx + ux * sp, cy + uy * sp, sp * (0.16 + 0.22 * q), q < 0.42 ? HUES[Math.floor(q * 60) % 6] : '#1C2430'); continue; }
      const x = cx + ux * sp, y = cy + uy * sp, inner = j <= 4;
      if (k === 3 && inner && q < 0.16) { g.strokeStyle = '#C9471A'; g.lineWidth = 2.4; g.beginPath(); g.arc(x, y, sp * 0.34, 0, 7); g.stroke(); continue; }
      if (k === 4 && inner) { const c = Math.min(segDist(ux, uy, -2.2, 0.2, -0.5, 1.9), segDist(ux, uy, -0.5, 1.9, 2.5, -1.8)) < 0.62; dot(g, x, y, sp * (c ? 0.46 : 0.17), c ? '#0B7A75' : '#1C2430'); continue; }
      if (k === 4 && j === 5) { dot(g, x, y, sp * 0.36, '#0B7A75'); continue; }
      if (k >= 5 && !inner) {
        if (k === 6 && j === last && i === 8) { g.strokeStyle = '#C9471A'; g.lineWidth = 3; g.beginPath(); g.arc(x, y, sp * 0.55, 0, 7); g.stroke(); continue; }
        dot(g, x, y, sp * 0.34, SIX[j - 5]); continue;
      }
      if (inner) dot(g, x, y, sp * 0.32, '#1C2430'); else { g.globalAlpha = 0.35; dot(g, x, y, sp * 0.1, '#1C2430'); g.globalAlpha = 1; }
    }
  }
}

const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
const word = document.querySelector('.word');
const uses = [...document.querySelectorAll('.uses button')];
const heroFocus = LABELS.map((_, k) => (k ? 0 : 1)), useFocus = [...heroFocus];
let current = 0, picked = 0, clock = 8, last = 0;

// Which drawing goes in which <canvas data-art="...">. Still ones are drawn once per resize.
const DRAW = {
  hero: (g, W, H, t) => ripple(g, W, H, t, heroFocus, { stray: true }),
  reach: (g, W, H, t) => ripple(g, W, H, t, useFocus, { dark: true }),
  book: (g, W, H, t) => halftone(g, W, H, t, book),
  packet: (g, W, H, t) => halftone(g, W, H, t, packet),
  group: (g, W, H, t) => halftone(g, W, H, t, group),
  join: (g, W, H) => stepDraw(g, W, H, 6)
};
const art = [...document.querySelectorAll('canvas[data-art]')].map((el) => {
  const name = el.dataset.art, step = name.match(/^step(\d)$/);
  return { el, draw: step ? (g, W, H) => stepDraw(g, W, H, +step[1]) : DRAW[name], still: !!step || name === 'join', seen: true };
});
const byCanvas = new Map(art.map((a) => [a.el, a]));

function paint(a) {
  const W = a.el.clientWidth, H = a.el.clientHeight; if (!W || !H) return;
  const d = Math.min(2, window.devicePixelRatio || 1), w = Math.round(W * d), h = Math.round(H * d);
  if (a.el.width !== w || a.el.height !== h) { a.el.width = w; a.el.height = h; }
  const g = a.el.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, W, H); a.draw(g, W, H, clock);
}
function ease(s) {
  LABELS.forEach((_, k) => {
    heroFocus[k] += ((k === current ? 1 : 0) - heroFocus[k]) * s;
    useFocus[k] += ((k === picked ? 1 : 0) - useFocus[k]) * s;
  });
}

const resized = new ResizeObserver((es) => es.forEach((e) => paint(byCanvas.get(e.target))));
const visible = new IntersectionObserver((es) => es.forEach((e) => { byCanvas.get(e.target).seen = e.isIntersecting; }));
art.forEach((a) => { resized.observe(a.el); if (!a.still) visible.observe(a.el); });

requestAnimationFrame(function tick(now) {
  requestAnimationFrame(tick);
  if (now - last < 40) return;
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (calm.matches) return;
  clock += dt; ease(0.22);
  art.forEach((a) => { if (!a.still && a.seen) paint(a); });
});
setInterval(() => {
  if (calm.matches) return;
  word.classList.add('out');
  setTimeout(() => { current = (current + 1) % WORDS.length; word.textContent = WORDS[current]; word.classList.remove('out'); }, 240);
}, 2800);

uses.forEach((button, k) => button.addEventListener('click', () => {
  picked = k;
  uses.forEach((b, j) => b.setAttribute('aria-pressed', j === k));
  if (calm.matches) { ease(1); art.forEach(paint); }
}));

// Until there is a sign-up service, the form opens an email draft. It never claims to have sent anything.
const form = document.querySelector('form');
form.addEventListener('submit', (e) => {
  e.preventDefault();
  const data = new FormData(form), to = form.getAttribute('action').replace('mailto:', '');
  const body = ['Please sign me up.', '', 'My email: ' + data.get('email'), 'I work with a: ' + (data.getAll('role').join(', ') || '(not said)'), 'A report I dread putting together: '].join('\r\n');
  form.querySelector('.status').textContent = `Your email app should open with a note to us. Press send there to finish. If nothing opens, write to ${to}.`;
  window.location.href = `mailto:${to}?subject=${encodeURIComponent('FinOps Commons sign-up')}&body=${encodeURIComponent(body)}`;
});
