// Every page language has the same text keys, including one label and one
// explanation for each estimate in the cue model.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LANGS, T } from '../web/i18n.js';
import { MODEL } from '../web/cues.js';

const keys = (o) => Object.keys(o).sort();

test('ar, fr and en have the same keys', () => {
  assert.deepEqual([...LANGS].sort(), ['ar', 'en', 'fr']);
  for (const l of LANGS) {
    assert.deepEqual(keys(T[l]), keys(T.en), l);
    for (const k of ['cue', 'from', 'level', 'gaze']) assert.deepEqual(keys(T[l][k]), keys(T.en[k]), `${l}.${k}`);
    assert.deepEqual(keys(T[l].cue), keys(MODEL.estimates), `${l}.cue`);
    assert.match(T[l].closedShare(12), /12/);
  }
});
