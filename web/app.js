// Camera cue page. Frames are analysed in this tab and dropped;
// nothing is uploaded or stored. The face model and its runtime are served from this site.
import { CueWindow, MODEL, cueFrame, estimate } from './cues.js';
import { LANGS, T, initialLang, saveLang } from './i18n.js';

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

let lang = initialLang();
const t = () => T[lang];
let statusKey = 'camOff';
let statusExtra = '';

let landmarker = null;
let stream = null;
let running = false;
let baseline = null;
let calibrating = null;
const windowed = new CueWindow(3000);
// Eye patterns (PERCLOS, blink rate) are read over a minute, as in the PERCLOS research.
const minute = new CueWindow(60000);
const EYES_READY_MS = 20000;
let lastRender = 0;

// Status lines are stored by key so they can be shown again in a new language.
function setStatus(key, extra = '') {
  statusKey = key;
  statusExtra = extra;
  $('cam-status').textContent = extra ? `${t()[key]} ${extra}` : t()[key];
}

async function loadModel() {
  if (landmarker) return landmarker;
  setStatus('loading');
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
    setStatus('askCam');
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
    const video = $('video');
    video.srcObject = stream;
    await video.play();
    running = true;
    windowed.clear();
    minute.clear();
    $('stop').disabled = false;
    $('neutral').disabled = false;
    setStatus('running');
    loop();
  } catch (e) {
    if (e && e.name === 'NotAllowedError') setStatus('declined'); else setStatus('cantStart', String(e && e.message ? e.message : e));
    stopCamera();
  }
}

function stopCamera() {
  running = false;
  if (stream) stream.getTracks().forEach((t) => t.stop());
  stream = null;
  $('video').srcObject = null;
  windowed.clear();
  minute.clear();
  $('start').disabled = !$('consent-checkbox').checked;
  $('stop').disabled = true;
  $('neutral').disabled = true;
  $('help').hidden = true;
  lastSummary = null;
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
    const frame = shapes ? cueFrame(shapes, baseline) : null;
    windowed.push(now, frame);
    // Eye closure is measured without the neutral-face offset, so a resting squint is not hidden.
    minute.push(now, shapes ? cueFrame(shapes) : null);
    if (now - lastRender > 400) {
      lastRender = now;
      render();
    }
  }
  requestAnimationFrame(loop);
}

function startNeutral() {
  calibrating = { until: performance.now() + 2000, frames: [] };
  setStatus('holdNeutral');
}

function finishNeutral() {
  const { frames } = calibrating;
  calibrating = null;
  if (!frames.length) {
    setStatus('noFaceNeutral');
    return;
  }
  baseline = {};
  for (const key of Object.keys(frames[0])) baseline[key] = frames.reduce((a, f) => a + f[key], 0) / frames.length;
  windowed.clear();
  minute.clear();
  $('clear-neutral').hidden = false;
  setStatus('neutralSet');
}

let lastSummary = null;
let lastEyes = null;
function render() {
  const s = windowed.summary();
  if (s) lastSummary = s;
  const m = minute.summary();
  const span = minute.items.length ? minute.items[minute.items.length - 1].t - minute.items[0].t : 0;
  lastEyes = m && span >= EYES_READY_MS ? m : null;
  paintEstimates();
}

function paintEstimates() {
  const s = lastSummary;
  if (!s) return;
  const L = t();
  const eyes = lastEyes;
  const r = estimate({ ...s, perclos: eyes ? eyes.perclos : 0 });
  $('coverage').textContent = r.coverage < 0.5 ? L.weak : L.coverage(Math.round(r.coverage * 100));
  $('estimates').replaceChildren(...r.estimates.map((e) => {
    const waiting = e.key === 'tired' && !eyes;
    const conf = waiting ? L.collecting : e.level === 'not seen' ? L.noEstimate : L.roughConf(Math.round(e.confidence * 100));
    const lv = waiting ? '' : `${L.level[e.level]} \u00b7 `;
    return el('div', { class: `est ${waiting ? 'not-seen' : e.level.replace(' ', '-')}` },
      el('div', { class: 'est-head' }, el('strong', {}, L.cue[e.key]), el('span', {}, `${lv}${conf}`)),
      bar(waiting ? 0 : e.score, `${L.cue[e.key]}: ${waiting ? L.collecting : L.level[e.level]}`));
  }));
  const gaze = s.gaze_down >= 0.35 ? L.gaze.down : s.gaze_down >= 0.15 ? L.gaze.little : L.gaze.ahead;
  const smile = r.smile >= 0.35 ? 'clear' : r.smile >= 0.15 ? 'slight' : 'not seen';
  $('extras').textContent = `${L.smiling}: ${L.level[smile]}`;
  const lines = [`${L.eyes}: ${gaze}`];
  if (eyes) lines.push(L.blinks(Math.round(eyes.blinks_per_min)), L.closedShare(Math.round(eyes.perclos * 100)));
  else lines.push(L.collecting);
  $('eye-lines').replaceChildren(...lines.map((x) => el('li', {}, x)));
  $('help').hidden = !(running && r.strong_signal);
}

function paintSources() {
  const L = t();
  $('sources').replaceChildren(...Object.keys(MODEL.estimates).map((k) => el('li', {}, el('strong', {}, `${L.cue[k]}: `), L.from[k])));
  $('research').replaceChildren(...Object.values(MODEL.sources).map((c) => el('li', { dir: 'ltr', lang: 'en' }, c)));
}

function applyLang(next) {
  lang = next;
  saveLang(lang);
  const L = t();
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  document.title = L.docTitle;
  document.querySelectorAll('[data-t]').forEach((n) => { n.textContent = L[n.dataset.t] ?? ''; });
  $('lang-group').setAttribute('aria-label', L.langLabel);
  document.querySelectorAll('#lang-group button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  $('video').setAttribute('aria-label', L.videoLabel);
  paintSources();
  setStatus(statusKey, statusExtra);
  paintEstimates();
}

function init() {
  for (const code of LANGS) {
    const b = el('button', { type: 'button', class: 'ghost lang', 'data-lang': code, lang: code }, T[code].langName);
    b.addEventListener('click', () => applyLang(code));
    $('lang-group').append(b);
  }
  $('consent-checkbox').checked = false;
  $('consent-checkbox').addEventListener('change', () => { $('start').disabled = !$('consent-checkbox').checked || running; if (!$('consent-checkbox').checked && running) stopCamera(); });
  $('start').addEventListener('click', start);
  $('stop').addEventListener('click', () => { stopCamera(); setStatus('camOff'); });
  $('neutral').addEventListener('click', startNeutral);
  $('clear-neutral').addEventListener('click', () => { baseline = null; windowed.clear(); $('clear-neutral').hidden = true; setStatus('neutralCleared'); });
  document.addEventListener('visibilitychange', () => { if (document.hidden && running) { stopCamera(); setStatus('hiddenOff'); } });
  applyLang(lang);
}

init();
