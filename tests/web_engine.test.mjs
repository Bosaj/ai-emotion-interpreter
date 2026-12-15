// The page's estimator must agree with core.py.
// Fixtures: scripts/make_fixtures.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CueWindow, MODEL, cueFrame, estimate, summarize, toShapeMap } from '../web/cues.js';
import { pyRound } from '../web/pyround.js';

const fx = JSON.parse(readFileSync(new URL('./fixtures/web_cases.json', import.meta.url)));

for (const c of fx.cues) {
  test(`cue estimates for "${c.name}" match Python`, () => {
    const frame = cueFrame(c.blendshapes);
    assert.deepEqual(frame, c.frame);
    assert.deepEqual(cueFrame(c.blendshapes, fx.baseline), c.frame_with_baseline);
    assert.deepEqual(summarize(Array(30).fill(frame), 3), c.summary_full);
    assert.deepEqual(estimate(c.summary_full), c.estimate_full);
    const shut = cueFrame({ ...c.blendshapes, eyeBlinkLeft: 0.9, eyeBlinkRight: 0.9 });
    const seq = [frame, frame, null, frame, shut, shut, frame, frame, frame, null, frame, shut];
    assert.deepEqual(summarize(seq, 2), c.summary_mixed);
    assert.deepEqual(estimate(c.summary_mixed), c.estimate_mixed);
  });
}

test('no face at all gives no estimate', () => {
  assert.deepEqual(summarize([null, null], 1), fx.empty.summary);
  assert.deepEqual(estimate(fx.empty.summary), fx.empty.estimate);
});

test('accepts MediaPipe category lists', () => {
  const cats = [{ categoryName: 'browInnerUp', score: 0.5 }, { categoryName: '_neutral', score: 0.2 }];
  assert.deepEqual(toShapeMap(cats), { browInnerUp: 0.5, _neutral: 0.2 });
  assert.equal(cueFrame(cats).au1_inner_brow_raise, 0.5);
});

test('rolling window drops old frames', () => {
  const w = new CueWindow(1000);
  const f = cueFrame({});
  w.push(0, f); w.push(500, null); w.push(1600, f);
  assert.equal(w.items.length, 1);
  assert.equal(w.summary().coverage, 1);
});

test('heavy eyes give a tiredness estimate that matches Python', () => {
  const h = fx.heavy_eyes;
  assert.deepEqual(cueFrame({ eyeBlinkLeft: 0.9, eyeBlinkRight: 0.9 }), h.closed);
  const seq = [...Array(20).fill(h.closed), ...Array(40).fill(h.opened), ...Array(5).fill(null)];
  assert.deepEqual(summarize(seq, 60), h.summary);
  assert.deepEqual(estimate(h.summary), h.estimate);
});

test('the model names a published source for every estimate', () => {
  for (const [key, rule] of Object.entries(MODEL.estimates)) assert.ok(MODEL.sources[rule.source], key);
  assert.deepEqual(Object.keys(MODEL.estimates), ['pain', 'sad', 'tense', 'tired']);
});

test('pyRound follows Python on ties', () => {
  assert.equal(pyRound(0.125, 2), 0.12);
  assert.equal(pyRound(0.375, 2), 0.38);
  assert.equal(pyRound(2.5), 2);
  assert.equal(pyRound(0.1 + 0.2, 4), 0.3);
});
