"""KStudio Fit Fam - New Year Fireworks (Streamlit version)

Try it locally:   pip install streamlit
                  streamlit run app.py

Streamlit runs on a server, so the animation is drawn in the visitor's own
browser: Python holds the settings and passes them to the JavaScript in GAME.
"""
import json

import streamlit as st

# ---------- Easy things to change ----------
SETTINGS = {
    "title": "KSTUDIO FIT FAM",
    "message": "Happy New Year 2027",
    "autoLaunch": True,     # False = only launch when someone taps
    # style: ponytail / long / short     gear: barbell / kettlebells / dumbbells
    "coaches": [
        {"name": "Coach Konea", "key": "k", "shirt": "#ff7814",
         "trousers": "#302e32", "hair": "#462819", "style": "ponytail",
         "gear": "barbell"},
        {"name": "Coach Nea", "key": "n", "shirt": "#3a373c",
         "trousers": "#ff7814", "hair": "#342420", "style": "long",
         "gear": "kettlebells"},
        {"name": "Coach Juno", "key": "j", "shirt": "#ffa532",
         "trousers": "#302e32", "hair": "#3e2a1e", "style": "short",
         "gear": "dumbbells"},
    ],
    "colours": [[255, 110, 10], [255, 150, 40], [255, 190, 70],
                [255, 80, 20], [255, 225, 150], [255, 245, 230]],
}
HEIGHT = 640                # height of the game in pixels
# -------------------------------------------

GAME = r"""
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  html, body { margin: 0; height: 100%; background: #080709; overflow: hidden; }
  body { display: flex; flex-direction: column; font-family: Arial, sans-serif; }
  #stage { flex: 1; min-height: 0; position: relative; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%;
           cursor: crosshair; touch-action: manipulation; }
  #buttons { display: flex; gap: 8px; padding: 8px; background: #1e1b1c; }
  button { flex: 1; min-height: 44px; border: 2px solid #ff7814; border-radius: 8px;
           background: #1e1b1c; color: #fff; font: bold 15px Arial, sans-serif;
           cursor: pointer; touch-action: manipulation; }
  button:hover { background: #3a2a1e; }
  button:focus-visible { outline: 3px solid #fff; }
  #finale { background: #ff7814; color: #161213; }
</style></head><body>
<div id="stage"><canvas id="c" role="img"
  aria-label="Blocky coaches lifting weights under fireworks"></canvas></div>
<div id="buttons"></div>
<script>
const S = __SETTINGS__;
const canvas = document.getElementById("c"), ctx = canvas.getContext("2d");
const glow = document.createElement("canvas"), g = glow.getContext("2d");
const bg = document.createElement("canvas"), b = bg.getContext("2d");
const TAU = Math.PI * 2, GRAVITY = 130, LIFT = GRAVITY * 2.5;
const rand = (lo, hi) => lo + Math.random() * (hi - lo);
const pick = list => list[Math.floor(Math.random() * list.length)];

let W = 960, H = 600, GROUND = 500, scale = 1;
let rockets = [], sparks = [], queue = [];
let time = 0, flash = 0, nextAuto = 0.5, turn = 0;
const people = S.coaches.map(c => ({...c, x: 0, launcher: 0, active: 0}));

// ---------- Layout: refit the scene to any screen shape ----------
function resize() {
  const box = canvas.getBoundingClientRect();
  if (!box.width || !box.height) return;
  const n = people.length, needed = n * 180 + 70, shape = box.width / box.height;
  H = 600; W = H * shape;
  if (W < needed) { W = needed; H = W / shape; }
  GROUND = H - 85;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  for (const layer of [canvas, glow, bg]) {
    layer.width = Math.round(box.width * dpr);
    layer.height = Math.round(box.height * dpr);
  }
  scale = canvas.width / W;
  for (const c of [ctx, g, b]) c.setTransform(scale, 0, 0, scale, 0, 0);
  const gap = Math.min(250, (W - 40) / n);
  people.forEach((p, i) => {
    p.x = W / 2 + (i - (n - 1) / 2) * gap - gap / 4 + 5;
    p.launcher = p.x + gap / 2;
  });
  drawBackground();
}

function drawBackground() {
  const sky = b.createLinearGradient(0, 0, 0, GROUND);
  sky.addColorStop(0, "#080709"); sky.addColorStop(0.35, "#080709");
  sky.addColorStop(1, "#672b0b");
  b.fillStyle = sky; b.fillRect(0, 0, W, H);
  for (let i = 0; i < 110; i++) {
    b.fillStyle = `rgba(255,240,225,${rand(0.3, 0.9)})`;
    b.fillRect(rand(0, W), rand(0, GROUND * 0.7), 1.4, 1.4);
  }
  b.fillStyle = "#141010"; b.beginPath();
  [[0, 70], [.16, 120], [.31, 170], [.42, 245], [.45, 232], [.48, 260], [.51, 238],
   [.55, 255], [.58, 225], [.71, 150], [.85, 115], [1, 80], [1, -5], [0, -5]]
    .forEach(([x, up]) => b.lineTo(x * W, GROUND - up));
  b.fill();
  b.fillStyle = "#1e1b1c"; b.fillRect(0, GROUND, W, H - GROUND);
  b.fillStyle = "#ff7814";
  for (let x = 0; x < W; x += 40) b.fillRect(x, GROUND, 20, 5);
}

// ---------- Fireworks ----------
const DUMBBELL = [];
for (const [l, t, w, h] of [[-90, -14, 180, 28], [-150, -80, 60, 160],
     [90, -80, 60, 160], [-190, -45, 40, 90], [150, -45, 40, 90]]) {
  for (let s = 0; s <= w; s += 20) DUMBBELL.push([l + s, t], [l + s, t + h]);
  for (let s = 20; s < h; s += 20) DUMBBELL.push([l, t + s], [l + w, t + s]);
}

function starPoint(c) {
  const r = c % 2 ? 100 : 240, a = TAU * c / 10 - Math.PI / 2;
  return [Math.cos(a) * r, Math.sin(a) * r];
}

function explode(x, y) {
  const shape = pick(["ball", "star", "heart", "dumbbell", "dumbbell"]);
  const main = pick(S.colours), second = pick(S.colours);
  const count = {ball: 130, dumbbell: DUMBBELL.length}[shape] || 90;
  for (let i = 0; i < count; i++) {
    let a = TAU * i / count, vx, vy;
    if (shape === "ball") {
      a = rand(0, TAU);
      const v = 230 * Math.sqrt(Math.random());
      vx = Math.cos(a) * v; vy = Math.sin(a) * v;
    } else if (shape === "star") {
      const at = i / count * 10, c = Math.floor(at), part = at - c;
      const p = starPoint(c), q = starPoint(c + 1);
      vx = p[0] + (q[0] - p[0]) * part; vy = p[1] + (q[1] - p[1]) * part;
    } else if (shape === "heart") {
      vx = 208 * Math.sin(a) ** 3;
      vy = -13 * (13 * Math.cos(a) - 5 * Math.cos(2 * a)
                  - 2 * Math.cos(3 * a) - Math.cos(4 * a));
    } else [vx, vy] = DUMBBELL[i];
    const life = rand(1.3, 2);
    sparks.push({x, y, vx, vy, life, max: life,
                 colour: shape === "ball" && i % 3 === 0 ? second : main});
  }
  flash = 1;
  boom();
}

function launch(person, tx, ty) {
  if (sparks.length > 2200) return;                 // keep older phones smooth
  tx = tx ?? rand(W * 0.16, W * 0.84);
  ty = ty ?? rand(H * 0.28, H * 0.48);
  const y = GROUND - 20, height = Math.max(60, y - Math.min(ty, GROUND - 100));
  const vy = -Math.sqrt(2 * LIFT * height);
  rockets.push({x: person.launcher, y, vy, vx: (tx - person.launcher) / (-vy / LIFT)});
  person.active = 2.1;
}

function finale() {
  if (queue.length) return;
  for (let i = 0; i < 15; i++)
    queue.push({at: time + i * 0.2, person: people[i % people.length]});
}

// ---------- Sound: browsers allow it only after the first tap ----------
let audio = null, noise = null;
function unlockSound() {
  try {
    if (!audio) {
      audio = new (window.AudioContext || window.webkitAudioContext)();
      const length = Math.floor(audio.sampleRate * 0.7);
      noise = audio.createBuffer(1, length, audio.sampleRate);
      const data = noise.getChannelData(0);
      let level = 0;
      for (let i = 0; i < length; i++) {
        level += (rand(-1, 1) - level) * 0.08;
        data[i] = level * 2 * (1 - i / length) ** 3;
      }
    }
    if (audio.state === "suspended") audio.resume();
  } catch (e) { audio = null; }
}
function boom() {
  if (!audio || audio.state !== "running") return;
  const source = audio.createBufferSource(), volume = audio.createGain();
  source.buffer = noise; volume.gain.value = 0.5;
  source.connect(volume).connect(audio.destination);
  source.start();
}

// ---------- Movement (60 steps a second on every screen) ----------
function step(dt) {
  time += dt;
  flash = Math.max(0, flash - dt * 3);
  if (S.autoLaunch && time > nextAuto) {
    launch(people[turn++ % people.length]);
    nextAuto = time + rand(1, 1.8);
  }
  while (queue.length && queue[0].at <= time) launch(queue.shift().person);

  rockets = rockets.filter(r => {
    r.vy += LIFT * dt; r.x += r.vx * dt; r.y += r.vy * dt;
    if (r.vy < 0) return true;
    explode(r.x, r.y);
    return false;
  });
  const drag = 0.25 ** dt;
  sparks = sparks.filter(s => {
    s.vx *= drag; s.vy = s.vy * drag + GRAVITY * 0.6 * dt;
    s.x += s.vx * dt; s.y += s.vy * dt; s.life -= dt;
    return s.life > 0;
  });
  for (const p of people) p.active = Math.max(0, p.active - dt);

  // Fade old light a little each step: this creates the trails.
  g.globalCompositeOperation = "destination-out";
  g.fillStyle = "rgba(0,0,0,0.09)"; g.fillRect(0, 0, W, H);
  g.globalCompositeOperation = "source-over";
  g.fillStyle = "#ffdc96";
  for (const r of rockets) { g.beginPath(); g.arc(r.x, r.y, 3, 0, TAU); g.fill(); }
  for (const s of sparks) {
    const f = s.life / s.max;
    g.fillStyle = `rgba(${s.colour},${f})`;
    g.beginPath(); g.arc(s.x, s.y, f > 0.5 ? 3 : 2, 0, TAU); g.fill();
  }
}

// ---------- Drawing ----------
function block(x, y, w, h, colour, r = 4) {
  ctx.fillStyle = colour; ctx.beginPath();
  if (ctx.roundRect) ctx.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2));
  else ctx.rect(x, y, w, h);
  ctx.fill();
}

function drawPerson(p) {
  const skin = "#e2ac7d", dark = "#231e2d", feet = GROUND + 30;
  const part = (c, x, y, w, h, r) => block(p.x + x, feet + y, w, h, c, r);
  ctx.fillStyle = "#0e0c0d"; ctx.beginPath();
  ctx.ellipse(p.x, feet + 1, 42, 7, 0, 0, TAU); ctx.fill();

  if (p.style === "long") part(p.hair, -29, -142, 58, 66, 8);
  if (p.style === "ponytail") {
    part(p.hair, 18, -146, 20, 16, 6);
    part(p.hair, 26 + Math.sin(time * 6) * 3, -138, 13, 50, 6);
  }
  part(p.trousers, -24, -46, 23, 46); part(p.trousers, 1, -46, 23, 46);
  part("#f0f0f5", -25, -8, 24, 8); part("#f0f0f5", 1, -8, 24, 8);
  part(p.shirt, -25, -98, 50, 54);
  part(skin, -21, -140, 42, 42, 8);
  part(p.hair, -23, -146, 46, 15, 6); part(p.hair, -23, -138, 11, 14, 3);
  if (p.style !== "short") part(p.hair, 14, -138, 9, 14, 3);
  part(dark, -11, -124, 6, 8, 2); part(dark, 5, -124, 6, 8, 2);
  if (p.active) part("#8c2832", -8, -112, 16, 9, 4);
  else {
    part(dark, -7, -108, 14, 3, 1);
    part(dark, -10, -111, 4, 4, 1); part(dark, 6, -111, 4, 4, 1);
  }

  const hand = p.active ? -138 + Math.sin(time * 9) * 28 : -62;
  for (const left of [-46, 26]) {
    const top = Math.min(hand, -98), bottom = Math.max(hand + 16, -76);
    part(skin, left + 2, top, 16, bottom - top);
    part(p.shirt, left, -98, 20, 22);
  }
  drawGear(p, part, hand + 8);
  for (const left of [-46, 26]) part(skin, left + 1, hand, 18, 16);
  text(p.name, p.x, GROUND + 56, 20, "#fff");
}

function drawGear(p, part, y) {
  const steel = "#cdc8c6", plate = "#5c585c";
  if (p.gear === "barbell") {
    part(steel, -84, y - 3, 168, 6, 2);
    for (const l of [-76, 64]) part(plate, l, y - 24, 12, 48, 3);
    for (const l of [-64, 55]) part("#ff7814", l, y - 17, 9, 34, 3);
  } else if (p.gear === "dumbbells") {
    for (const m of [-36, 36]) {
      part(steel, m - 16, y - 3, 32, 6, 2);
      part(plate, m - 22, y - 12, 10, 24, 3); part(plate, m + 12, y - 12, 10, 24, 3);
    }
  } else if (p.gear === "kettlebells") {
    for (const m of [-36, 36]) {
      part(steel, m - 12, y - 4, 24, 18, 6); part(plate, m - 16, y + 8, 32, 28, 12);
    }
  }
}

function text(words, x, y, size, colour) {
  ctx.font = `bold ${size}px Arial, sans-serif`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillStyle = "#000"; ctx.fillText(words, x + 2, y + 2);
  ctx.fillStyle = colour; ctx.fillText(words, x, y);
}

function draw() {
  ctx.drawImage(bg, 0, 0, W, H);
  ctx.globalCompositeOperation = "lighter";
  if (flash) { ctx.fillStyle = `rgba(255,128,0,${flash * 0.08})`; ctx.fillRect(0, 0, W, H); }
  ctx.drawImage(glow, 0, 0, W, H);
  ctx.globalCompositeOperation = "source-over";

  const bob = Math.sin(time * 2) * 3, size = Math.min(56, W / (S.title.length * 0.76));
  text(S.title, W / 2, 46 + bob, size, "#ff8219");
  text(S.message, W / 2, 50 + size * 0.9 + bob, size * 0.5, "#fff");
  for (const p of people) {
    block(p.launcher - 20, GROUND + 14, 40, 16, "#4b4648", 3);
    block(p.launcher - 10, GROUND - 22, 20, 38, "#ff7814", 3);
  }
  people.forEach(drawPerson);
}

// ---------- Controls ----------
const bar = document.getElementById("buttons");
function addButton(label, action, id) {
  const button = document.createElement("button");
  button.textContent = label;
  if (id) button.id = id;
  button.onclick = () => { unlockSound(); action(); };
  bar.append(button);
}
people.forEach(p => addButton(p.name.split(" ").pop(), () => launch(p)));
addButton("Finale", finale, "finale");

canvas.addEventListener("click", e => {
  unlockSound();
  const box = canvas.getBoundingClientRect();
  const x = (e.clientX - box.left) * W / box.width;
  const y = (e.clientY - box.top) * H / box.height;
  launch(people.reduce((a, p) =>
    Math.abs(p.launcher - x) < Math.abs(a.launcher - x) ? p : a), x, y);
});
addEventListener("keydown", e => {
  if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  const person = people.find(p => p.key === e.key.toLowerCase());
  if (person) { unlockSound(); launch(person); }
  if (e.code === "Space") { e.preventDefault(); unlockSound(); finale(); }
});

// ---------- Main loop ----------
new ResizeObserver(resize).observe(canvas);
resize();
let last = performance.now(), waiting = 0;
function frame(now) {
  waiting = Math.min(waiting + (now - last) / 1000, 0.1);
  last = now;
  while (waiting >= 1 / 60) { step(1 / 60); waiting -= 1 / 60; }
  draw();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
</script></body></html>
"""

st.set_page_config(page_title="KStudio Fit Fam Fireworks", page_icon="🎆",
                   layout="wide")
st.markdown("""<style>
  .stApp, [data-testid="stHeader"] { background: #080709; }
  .block-container { padding: 3.5rem 0.5rem 0.5rem; }
  [data-testid="stCaptionContainer"] { color: #ebd7c3; text-align: center; }
</style>""", unsafe_allow_html=True)

settings_json = json.dumps(SETTINGS).replace("<", "\\u003c")
st.iframe(GAME.strip().replace("__SETTINGS__", settings_json), height=HEIGHT,
          alt="KStudio Fit Fam fireworks game")
st.caption("Tap a coach's button to launch, or tap the sky to aim. "
           "Sound starts after your first tap.")
