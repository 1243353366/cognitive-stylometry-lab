// Golden parity: JS engine output must match Python engine output
// on the same fixtures. Golden files are generated from Python by
// worker/test/make_golden.py; regenerate after any engine change
// on either side and review the diff.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { explain, parseRecord, renderText } from '../src/engine.js';

const fixtures = JSON.parse(
  readFileSync(new URL('./fixtures.json', import.meta.url), 'utf8'),
);
const golden = JSON.parse(
  readFileSync(new URL('./golden.json', import.meta.url), 'utf8'),
);

for (const [name, record] of Object.entries(fixtures)) {
  test(`parity: ${name}`, () => {
    const ingested = parseRecord(record);
    assert.deepEqual(ingested, golden[name].ingested);
    const explained = explain(ingested);
    assert.deepEqual(explained, golden[name].explained);
    assert.equal(renderText(explained), golden[name].rendered);
  });
}
