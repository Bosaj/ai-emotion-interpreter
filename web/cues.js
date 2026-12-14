// Port of BlendshapeCueEstimator (src/emotion_ai/core.py). Pure functions, no DOM.
// tests/web_cues.test.mjs checks it against fixtures written by the Python code.
import DATA from './data.js';
import { pyRound } from './pyround.js';

const { sources: SOURCES, levels: LEVELS, confidenceCap: CAP, blinkClosed: BLINK } = DATA.cues;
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
  const summary = { frames: frames.length, coverage: 0, blinks_per_min: 0 };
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
  return summary;
}

function level(score) {
  let label = LEVELS[0][0];
  for (const [name, floor] of LEVELS) if (score >= floor) label = name;
  return label;
}

export function estimate(s) {
  const damp = 1 - 0.6 * clamp01(s.au12_smile);
  const raw = {
    pain: (s.au4_brow_lower + Math.max(s.au6_cheek_raise, s.au7_lid_tighten)
      + Math.max(s.au9_nose_wrinkle, s.au10_upper_lip_raise) + s.au43_eyes_closed) / 4,
    sad: (s.au1_inner_brow_raise + s.au4_brow_lower + s.au15_lip_corner_down) / 3,
    tense: (s.au4_brow_lower + s.au7_lid_tighten + s.au24_lip_press) / 3,
  };
  const coverage = clamp01(s.coverage);
  const [low, high] = [LEVELS[1][1], LEVELS[2][1]];
  const estimates = Object.entries(raw).map(([key, val]) => {
    const score = pyRound(clamp01(val * damp), 3);
    const lv = level(score);
    const strength = clamp01((score - low) / (high - low));
    const confidence = lv === 'not seen' ? 0 : pyRound(Math.min(CAP, (0.3 + 0.5 * strength) * coverage), 2);
    return { key, score, level: lv, confidence };
  });
  return {
    estimates,
    smile: pyRound(clamp01(s.au12_smile), 3),
    coverage: pyRound(coverage, 2),
    strong_signal: coverage >= 0.6 && estimates.some((e) => e.level === 'clear'),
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
    return summarize(this.items.map((i) => i.frame), Math.max(span, this.windowMs / 1000));
  }

  clear() {
    this.items = [];
  }
}
