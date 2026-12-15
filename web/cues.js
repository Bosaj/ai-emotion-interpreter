// Port of BlendshapeCueEstimator (src/emotion_ai/core.py). Pure functions, no DOM.
// tests/web_cues.test.mjs checks it against fixtures written by the Python code.
import DATA from './data.js';
import { pyRound } from './pyround.js';

// Rules, thresholds and sources: src/emotion_ai/cue_model.json (copied into data.js).
export const MODEL = DATA.cueModel;
const { blendshapes: SOURCES, levels: LEVELS, confidence_cap: CAP, blink_closed: BLINK, perclos_closed: PERCLOS } = MODEL;
export const CUES = Object.keys(SOURCES);
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const sum = (xs) => xs.reduce((a, b) => a + b, 0);

// MediaPipe gives [{ categoryName, score }]; tests pass a plain { name: score } object.
export function toShapeMap(categories) {
  if (!Array.isArray(categories)) return categories || {};
  return Object.fromEntries(categories.map((c) => [c.categoryName, c.score]));
}

export function cueFrame(blendshapes, baseline = null) {
  const shapes = toShapeMap(blendshapes);
  const frame = {};
  for (const [cue, names] of Object.entries(SOURCES)) {
    let val = sum(names.map((n) => Number(shapes[n] ?? 0))) / names.length;
    if (baseline) val = Math.max(0, val - (baseline[cue] ?? 0));
    frame[cue] = pyRound(val, 4);
  }
  return frame;
}

export function summarize(frames, windowSec) {
  if (!(windowSec > 0)) throw new Error('window_sec must be positive.');
  const seen = frames.filter((f) => f !== null && f !== undefined);
  const summary = { frames: frames.length, coverage: 0, blinks_per_min: 0, perclos: 0 };
  for (const cue of CUES) summary[cue] = 0;
  if (!seen.length) return summary;
  summary.coverage = pyRound(seen.length / frames.length, 4);
  for (const cue of CUES) summary[cue] = pyRound(sum(seen.map((f) => f[cue])) / seen.length, 4);
  let blinks = 0;
  let closed = false;
  for (const f of seen) {
    const now = f.au43_eyes_closed >= BLINK;
    if (now && !closed) blinks += 1;
    closed = now;
  }
  summary.blinks_per_min = pyRound((blinks * 60) / windowSec, 2);
  summary.perclos = pyRound(seen.filter((f) => f.au43_eyes_closed >= PERCLOS).length / seen.length, 4);
  return summary;
}

function level(score) {
  let label = LEVELS[0][0];
  for (const [name, floor] of LEVELS) if (score >= floor) label = name;
  return label;
}

export function estimate(s) {
  const damp = 1 - MODEL.smile.damp * clamp01(s[MODEL.smile.cue]);
  const coverage = clamp01(s.coverage);
  const [low, high] = [LEVELS[1][1], LEVELS[2][1]];
  let strong = false;
  const estimates = Object.entries(MODEL.estimates).map(([key, rule]) => {
    let val = sum(rule.terms.map((term) => Math.max(...term.map((c) => s[c])))) / rule.terms.length;
    if (rule.smile_damped) val *= damp;
    const score = pyRound(clamp01(val), 3);
    const lv = level(score);
    const strength = clamp01((score - low) / (high - low));
    const confidence = lv === 'not seen' ? 0 : pyRound(Math.min(CAP, (0.3 + 0.5 * strength) * coverage), 2);
    if (rule.help_trigger && lv === 'clear') strong = true;
    return { key, score, level: lv, confidence };
  });
  return {
    estimates,
    smile: pyRound(clamp01(s[MODEL.smile.cue]), 3),
    coverage: pyRound(coverage, 2),
    strong_signal: coverage >= 0.6 && strong,
  };
}

// Rolling window of timestamped frames (null = no face in that frame).
export class CueWindow {
  constructor(windowMs = 3000) {
    this.windowMs = windowMs;
    this.items = [];
  }

  push(tMs, frame) {
    this.items.push({ t: tMs, frame });
    while (this.items.length && tMs - this.items[0].t > this.windowMs) this.items.shift();
  }

  summary() {
    if (!this.items.length) return null;
    const span = Math.max(1, this.items[this.items.length - 1].t - this.items[0].t) / 1000;
    return summarize(this.items.map((i) => i.frame), span);
  }

  clear() {
    this.items = [];
  }
}
