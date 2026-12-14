// Camera cue page and IPIP-50 self-check. Frames are analysed in this tab and dropped;
// nothing is uploaded or stored. The face model and its runtime are served from this site.
import { CueWindow, cueFrame, estimate } from './cues.js';
import { IPIP, scoreResponses } from './ipip.js';

const $ = (id) => document.getElementById(id);
const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...kids);
  return n;
};
// Bar fill set through the CSSOM, which the page's CSP allows (style attributes are blocked).
const bar = (fraction, label) => {
  const fill = el('span');
  fill.style.width = `${Math.round(Math.max(0, Math.min(1, fraction)) * 100)}%`;
  return el('div', label ? { class: 'bar', role: 'img', 'aria-label': label } : { class: 'bar' }, fill);
};

const LABELS = {
  pain: { name: 'Looks in pain', from: 'lowered brows, tightened eyelids or raised cheeks, wrinkled nose or raised upper lip, closed eyes' },
  sad: { name: 'Looks sad', from: 'raised inner brows, lowered brows, lip corners pulled down' },
  tense: { name: 'Looks tense or strained', from: 'lowered brows, tightened eyelids, pressed lips' },
};
const ALTERNATIVES = 'Concentration, bright light or glare, tiredness, the camera angle, glasses, or simply how this person’s face rests can all look the same to the camera.';

let landmarker = null;
let stream = null;
let running = false;
let baseline = null;
let calibrating = null;
const windowed = new CueWindow(3000);
let lastRender = 0;

function setStatus(text) {
  $('cam-status').textContent = text;
}

async function loadModel() {
  if (landmarker) return landmarker;
  setStatus('Loading the face model (about 18 MB, once)…');
  const { FaceLandmarker, FilesetResolver } = await import('./vendor/mediapipe/vision_bundle.mjs');
  const fileset = await FilesetResolver.forVisionTasks(new URL('./vendor/mediapipe/wasm', location.href).href.replace(/\/$/, ''));
  const options = (delegate) => ({
    baseOptions: { modelAssetPath: new URL('./models/face_landmarker.task', location.href).href, delegate },
    runningMode: 'VIDEO',
    numFaces: 1,
    outputFaceBlendshapes: true,
  });
  try {
    landmarker = await FaceLandmarker.createFromOptions(fileset, options('GPU'));
  } catch {
    landmarker = await FaceLandmarker.createFromOptions(fileset, options('CPU'));
  }
  return landmarker;
}

async function start() {
  if (!$('consent-checkbox').checked) return;
  $('start').disabled = true;
  try {
    await loadModel();
    setStatus('Asking for the camera…');
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
    const video = $('video');
    video.srcObject = stream;
    await video.play();
    running = true;
    windowed.clear();
    $('stop').disabled = false;
    $('neutral').disabled = false;
    setStatus('Running on this device. Nothing is recorded or sent.');
    loop();
  } catch (e) {
    setStatus(e && e.name === 'NotAllowedError' ? 'Camera access was declined, so nothing runs.' : `Could not start: ${e && e.message ? e.message : e}`);
    stopCamera();
  }
}

function stopCamera() {
  running = false;
  if (stream) stream.getTracks().forEach((t) => t.stop());
  stream = null;
  $('video').srcObject = null;
  windowed.clear();
  $('start').disabled = !$('consent-checkbox').checked;
  $('stop').disabled = true;
  $('neutral').disabled = true;
  $('help').hidden = true;
}

let lastVideoTime = -1;
function loop() {
  if (!running) return;
  const video = $('video');
  const now = performance.now();
  if (video.readyState >= 2 && video.currentTime !== lastVideoTime) {
    lastVideoTime = video.currentTime;
    const res = landmarker.detectForVideo(video, now);
    const shapes = res.faceBlendshapes && res.faceBlendshapes[0] ? res.faceBlendshapes[0].categories : null;
    if (calibrating) {
      if (shapes) calibrating.frames.push(cueFrame(shapes));
      if (now >= calibrating.until) finishNeutral();
    }
    windowed.push(now, shapes ? cueFrame(shapes, baseline) : null);
    if (now - lastRender > 400) {
      lastRender = now;
      render();
    }
  }
  requestAnimationFrame(loop);
}

function startNeutral() {
  calibrating = { until: performance.now() + 2000, frames: [] };
  setStatus('Keep a relaxed, everyday face for 2 seconds…');
}

function finishNeutral() {
  const { frames } = calibrating;
  calibrating = null;
  if (!frames.length) {
    setStatus('No face was found, so the neutral face was not set.');
    return;
  }
  baseline = {};
  for (const key of Object.keys(frames[0])) baseline[key] = frames.reduce((a, f) => a + f[key], 0) / frames.length;
  windowed.clear();
  $('clear-neutral').hidden = false;
  setStatus('Neutral face set. Estimates now show changes from it.');
}

function render() {
  const s = windowed.summary();
  if (!s) return;
  const r = estimate(s);
  $('coverage').textContent = r.coverage < 0.5 ? 'A face is found in under half of the frames, so the estimates below are weak. Face the camera in good light.' : `Face found in ${Math.round(r.coverage * 100)}% of frames over the last 3 seconds.`;
  $('estimates').replaceChildren(...r.estimates.map((e) => {
    const conf = e.level === 'not seen' ? 'no estimate' : `rough estimate, confidence ${Math.round(e.confidence * 100)}%`;
    return el('div', { class: `est ${e.level.replace(' ', '-')}` },
      el('div', { class: 'est-head' }, el('strong', {}, LABELS[e.key].name), el('span', {}, `${e.level} · ${conf}`)),
      bar(e.score, `${LABELS[e.key].name}: ${e.level}`));
  }));
  const gaze = s.gaze_down >= 0.35 ? 'clearly down' : s.gaze_down >= 0.15 ? 'a little down' : 'mostly ahead';
  $('extras').textContent = `Smiling: ${r.smile >= 0.35 ? 'clear' : r.smile >= 0.15 ? 'slight' : 'not seen'} · Eyes looking ${gaze} · About ${Math.round(s.blinks_per_min)} blinks a minute`;
  $('help').hidden = !r.strong_signal;
}

function buildIpip() {
  const opts = ['Very inaccurate', 'Moderately inaccurate', 'Neither', 'Moderately accurate', 'Very accurate'];
  $('ipip-items').replaceChildren(...IPIP.items.map((item) => el('fieldset', { class: 'item' },
    el('legend', {}, `${item.id}. ${item.text}`),
    el('div', { class: 'scale' }, ...opts.map((o, i) => el('label', {}, el('input', { type: 'radio', name: `q${item.id}`, value: String(i + 1) }), o))))));
}

function scoreIpip() {
  const answers = {};
  const missing = [];
  for (const item of IPIP.items) {
    const picked = document.querySelector(`input[name=q${item.id}]:checked`);
    if (picked) answers[item.id] = Number(picked.value); else missing.push(item.id);
  }
  if (missing.length) {
    $('ipip-result').replaceChildren(el('p', { class: 'warn', role: 'alert' }, `${missing.length} statements still need an answer (first: number ${missing[0]}).`));
    return;
  }
  const r = scoreResponses(answers);
  $('ipip-result').replaceChildren(
    ...IPIP.factors.map((f) => {
      const v = r.factor_averages_1_to_5[f];
      return el('div', { class: 'est' },
        el('div', { class: 'est-head' }, el('strong', {}, IPIP.factorNames[f]), el('span', {}, `${v} of 5`)),
        bar((v - 1) / 4));
    }),
    el('p', {}, r.reflection_prompt),
    el('p', { class: 'muted' }, 'These are your raw averages from 1 to 5. No comparison with other people is applied. They describe how you see yourself today, not a diagnosis.'));
}

function init() {
  for (const [key, v] of Object.entries(LABELS)) $('sources').append(el('li', {}, el('strong', {}, `${v.name}: `), v.from));
  $('alternatives').textContent = ALTERNATIVES;
  $('consent-checkbox').checked = false;
  $('consent-checkbox').addEventListener('change', () => { $('start').disabled = !$('consent-checkbox').checked || running; if (!$('consent-checkbox').checked && running) stopCamera(); });
  $('start').addEventListener('click', start);
  $('stop').addEventListener('click', () => { stopCamera(); setStatus('Camera off.'); });
  $('neutral').addEventListener('click', startNeutral);
  $('clear-neutral').addEventListener('click', () => { baseline = null; windowed.clear(); $('clear-neutral').hidden = true; setStatus('Neutral face cleared.'); });
  document.addEventListener('visibilitychange', () => { if (document.hidden && running) { stopCamera(); setStatus('Camera turned off because the page was hidden.'); } });
  buildIpip();
  $('ipip-score').addEventListener('click', scoreIpip);
}

init();
