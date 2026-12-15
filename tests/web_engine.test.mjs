// The page's estimator and questionnaire must agree with core.py.
// Fixtures: scripts/make_fixtures.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CueWindow, cueFrame, estimate, summarize, toShapeMap } from '../web/cues.js';
import { IPIP, scoreResponses } from '../web/ipip.js';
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

test('IPIP banks have 50 items in each language and scoring matches Python', () => {
  for (const lang of ['en', 'ar', 'fr']) assert.equal(IPIP.banks[lang].length, 50);
  assert.equal(IPIP.banks.en[0].text, 'Am the life of the party.');
  assert.equal(IPIP.banks.ar[2].reverse, true);
  assert.equal(IPIP.banks.fr[2].reverse, false);
  for (const c of Object.values(fx.ipip)) assert.deepEqual(scoreResponses(c.answers, c.language), c.result);
  assert.throws(() => scoreResponses(fx.ipip.all_fives_en.answers, 'de'), /language/);
  assert.throws(() => scoreResponses({ 1: 5 }), /Expected 50/);
});

test('pyRound follows Python on ties', () => {
  assert.equal(pyRound(0.125, 2), 0.12);
  assert.equal(pyRound(0.375, 2), 0.38);
  assert.equal(pyRound(2.5), 2);
  assert.equal(pyRound(0.1 + 0.2, 4), 0.3);
});
