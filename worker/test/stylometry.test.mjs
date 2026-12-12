// Stylometry layer (action verbs + pronoun distancing), JS side.
// Synthetic examples only; parity with Python is pinned by
// parity.test.mjs golden fixtures.
import assert from 'node:assert/strict';
import test from 'node:test';

import { annotateSegment, explain, parseRecord } from '../src/engine.js';

test('pronoun classes and verb abstraction', () => {
  const anns = annotateSegment(
    "I'm sure he struck the table and threatened her.",
  );
  const pronouns = anns
    .filter((a) => a.category === 'pronoun_reference')
    .map((a) => a.value);
  assert.ok(pronouns.includes("first_person_singular:i'm"));
  assert.ok(pronouns.includes('third_person:he'));
  const abstraction = anns
    .filter((a) => a.category === 'verb_abstraction')
    .map((a) => a.value);
  assert.ok(abstraction.includes('descriptive_action:struck'));
  assert.ok(abstraction.includes('interpretive_action:threatened'));
});

test('synthetic third-person-action extreme selects no explanation', () => {
  const text = 'He entered the room. He took the phone. '.repeat(30);
  const explained = explain(
    parseRecord({ screenshot_id: 'synthetic-1', transcription: text }),
  );
  const layer = explained.writing_profile.stylometry_layer;
  assert.equal(layer.observed.first_person_singular_share_of_pronouns, 0);
  assert.ok(layer.observed.third_person_action_segments > 0);
  const blob = JSON.stringify(layer).toLowerCase();
  assert.ok(blob.includes('fictional'));
  assert.ok(blob.includes('not estimated'));
  for (const banned of [
    'distancing_score', 'deception_score', 'credibility_score',
    'diagnosis_score', 'risk_score',
  ]) {
    assert.ok(!blob.includes(banned), banned);
  }
});
