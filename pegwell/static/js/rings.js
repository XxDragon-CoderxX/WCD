// The landing page's artwork: the painted outline of an item, echoed outward like lines on a map.
//
// 1. Draw the item from items.svg, small, on a hidden canvas.
// 2. For every point, measure the distance to the drawing. That gives a landscape of distances.
// 3. Trace a line through all the points at the same distance, for 17 distances.
// Searching for another item blends one landscape into the other, so the lines flow.

import { motionIsOff } from "./motion.js";

const GRID = 132;        // points along each side of the landscape
const FINE = GRID * 3;   // the drawing is measured three times finer, then averaged
const DRAWING = 0.4;     // how much of the picture the item fills
const RINGS = 17;
const GAP = 3.1;         // grid points between two rings
const MORPH_MS = 800;
const WAIT_MS = 150;
const FAR = 1e8;

const canvas = document.querySelector("[data-rings]");
const form = document.querySelector("[data-find]");
const answer = document.querySelector("[data-found]");
const landscapes = new Map();
const lean = { x: 0, y: 0 };
let [before, after, share, frame, shown] = [null, null, 1, 0, ""];

// ---------- 1 and 2. From a drawing to a landscape of distances ----------

const drawings = fetch("/static/art/items.svg").then((response) => response.text())
  .then((text) => new DOMParser().parseFromString(text, "image/svg+xml"));

async function picture(name) {
  const symbol = (await drawings).getElementById(name);
  const svg = (await drawings).documentElement.cloneNode(false);
  for (const { name: key, value } of symbol.attributes) if (key !== "id") svg.setAttribute(key, value);
  svg.setAttribute("width", 120);
  svg.setAttribute("height", 120);
  svg.append(...symbol.cloneNode(true).childNodes);
  // Only the shape matters, so every color becomes black.
  const text = new XMLSerializer().serializeToString(svg).replace(/var\(--item-\w\)/g, "black");
  const image = new Image();
  image.src = `data:image/svg+xml,${encodeURIComponent(text)}`;
  await image.decode();
  return image;
}

// The exact distance from every point to the nearest point that counts (Felzenszwalb and
// Huttenlocher's method). It runs along one row or column at a time: each counting point makes a
// parabola, and the lowest parabola above a place gives its distance squared.
function distances(counts) {
  const values = Float32Array.from(counts, (does) => (does ? 0 : FAR));
  const [lowest, edges, line] = [new Int32Array(FINE), new Float64Array(FINE + 1), new Float64Array(FINE)];

  function run(start, step) {
    for (let i = 0; i < FINE; i += 1) line[i] = values[start + i * step];
    let n = 0;
    lowest[0] = 0;
    edges[0] = -FAR * FAR;
    edges[1] = FAR * FAR;
    for (let i = 1; i < FINE; i += 1) {
      const meets = (p) => (line[i] + i * i - line[p] - p * p) / (2 * i - 2 * p);
      let at = meets(lowest[n]);
      while (n > 0 && at <= edges[n]) {
        n -= 1;
        at = meets(lowest[n]);
      }
      n += 1;
      lowest[n] = i;
      edges[n] = at;
      edges[n + 1] = FAR * FAR;
    }
    n = 0;
    for (let i = 0; i < FINE; i += 1) {
      while (edges[n + 1] < i) n += 1;
      values[start + i * step] = (i - lowest[n]) ** 2 + line[lowest[n]];
    }
  }

  for (let row = 0; row < FINE; row += 1) run(row * FINE, 1);
  for (let column = 0; column < FINE; column += 1) run(column, FINE);
  return values;
}

// Above zero outside the drawing and below zero inside it.
async function landscape(name) {
  if (landscapes.has(name)) return landscapes.get(name);
  const image = await picture(name);
  const small = Object.assign(document.createElement("canvas"), { width: FINE, height: FINE });
  const context = small.getContext("2d", { willReadFrequently: true });
  const size = FINE * DRAWING;
  context.drawImage(image, (FINE - size) / 2, (FINE - size) / 2, size, size);
  const pixels = context.getImageData(0, 0, FINE, FINE).data;
  const inside = Array.from({ length: FINE * FINE }, (_, n) => pixels[n * 4 + 3] > 127);
  const [outward, inward] = [distances(inside), distances(inside.map((is) => !is))];
  const heights = new Float32Array(GRID * GRID);
  for (let n = 0; n < FINE * FINE; n += 1) {
    const place = Math.floor(Math.floor(n / FINE) / 3) * GRID + Math.floor((n % FINE) / 3);
    heights[place] += (Math.sqrt(outward[n]) - Math.sqrt(inward[n])) / 27;
  }
  landscapes.set(name, heights);
  return heights;
}

// ---------- 3. From a landscape to lines ----------

// The landscape right now: between two items, and leaning a little toward the pointer.
function heightsNow() {
  const eased = 1 - (1 - share) ** 3;
  return after.map((height, n) => {
    const from = before ? before[n] : height;
    const distance = from + (height - from) * eased;
    const [x, y] = [n % GRID, Math.floor(n / GRID)];
    const wave = 4.6 * Math.sin(x * 0.062 + lean.x * 1.4) * Math.cos(y * 0.071 + lean.y * 1.4);
    return distance + Math.min(1, distance / 26) * wave;
  });
}

// Walk over every square of four points. Where a ring crosses a square's sides, join the crossings.
function traceRings(heights, scale) {
  const paths = Array.from({ length: RINGS }, () => new Path2D());
  for (let y = 0; y < GRID - 1; y += 1) {
    for (let x = 0; x < GRID - 1; x += 1) {
      const n = y * GRID + x;
      const [a, b, c, d] = [heights[n], heights[n + 1], heights[n + GRID + 1], heights[n + GRID]];
      const highest = Math.max(a, b, c, d);
      for (let ring = Math.max(0, Math.ceil((Math.min(a, b, c, d) - 0.6) / GAP)); ring < RINGS; ring += 1) {
        const level = ring * GAP + 0.6;
        if (level >= highest) break;
        const along = (from, to) => (level - from) / (to - from);
        const crossings = [];
        if (a < level !== b < level) crossings.push([x + along(a, b), y]);
        if (b < level !== c < level) crossings.push([x + 1, y + along(b, c)]);
        if (d < level !== c < level) crossings.push([x + along(d, c), y + 1]);
        if (a < level !== d < level) crossings.push([x, y + along(a, d)]);
        for (let m = 0; m + 1 < crossings.length; m += 2) {
          paths[ring].moveTo(crossings[m][0] * scale, crossings[m][1] * scale);
          paths[ring].lineTo(crossings[m + 1][0] * scale, crossings[m + 1][1] * scale);
        }
      }
    }
  }
  return paths;
}

function draw() {
  if (!after || !canvas.clientWidth) return;
  const width = Math.round(canvas.clientWidth * Math.min(2, window.devicePixelRatio));
  if (canvas.width !== width) canvas.width = canvas.height = width;
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, width, width);
  const colors = getComputedStyle(canvas);
  const light = context.createLinearGradient(0, width * 0.15, width, width * 0.9);
  ["--ring-start", "--ring-middle", "--ring-end"].forEach((name, n) => light.addColorStop(n / 2, colors.getPropertyValue(name).trim()));
  context.strokeStyle = light;
  context.lineCap = "round";
  traceRings(heightsNow(), width / GRID).forEach((path, ring) => {
    context.globalAlpha = (1 - ring / RINGS) ** 0.9;
    context.lineWidth = (width / GRID) * (ring ? 0.42 : 0.8);
    context.stroke(path);
  });
  canvas.dataset.shows = share < 1 ? "" : shown;
}

// ---------- Showing an item, the pointer, and the search bar ----------

async function show(name) {
  if (name === shown) return;
  shown = name;
  const next = await landscape(name);
  if (shown !== name) return;
  [before, after] = [after, next];
  window.cancelAnimationFrame(frame);
  if (!before || motionIsOff()) {
    share = 1;
    draw();
    return;
  }
  const started = performance.now();
  (function step(now) {
    share = Math.min(1, Math.max(0, (now - started) / MORPH_MS));
    draw();
    if (share < 1) frame = window.requestAnimationFrame(step);
  })(started);
}

document.addEventListener("pointermove", (event) => {
  if (share < 1 || motionIsOff() || event.pointerType === "touch") return;
  lean.x = (event.clientX / window.innerWidth) * 2 - 1;
  lean.y = (event.clientY / window.innerHeight) * 2 - 1;
  window.cancelAnimationFrame(frame);
  frame = window.requestAnimationFrame(draw);
});

async function search() {
  const typed = form.elements.q.value.trim();
  if (typed.length < 2) {
    answer.replaceChildren();
    return;
  }
  const response = await fetch(`/api/find?${new URLSearchParams({ q: typed })}`).catch(() => null);
  if (!response?.ok || typed !== form.elements.q.value.trim()) return;
  const { found } = await response.json();
  if (!found) {
    answer.textContent = "Nothing by that name yet. Try tent, chairs or speaker.";
    return;
  }
  const link = Object.assign(document.createElement("a"), { className: "link link--row", href: found.link, textContent: found.text });
  answer.replaceChildren(link);
  show(found.art);
}

let timer;
form.addEventListener("input", () => {
  window.clearTimeout(timer);
  timer = window.setTimeout(search, WAIT_MS);
});
window.addEventListener("resize", draw);
// Dark mode changes the colors, which a canvas cannot do by itself.
new MutationObserver(draw).observe(document.documentElement, { attributeFilter: ["data-theme"] });
show("canopy").then(() => { if (form.elements.q.value) search(); });
