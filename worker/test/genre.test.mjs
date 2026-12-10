// Layer 0 in the JavaScript engine: directive detection, genre gates,
// and the two counters that used to count silence. Parity with Python
// is enforced separately by parity.test.mjs; these tests pin the
// behaviour itself, so a Python-side change that breaks the gates
// fails here as well as there.
import assert from 'node:assert/strict';
import test from 'node:test';

import {
  classifyGenre,
  directiveVerb,
  explain,
  isHeading,
  parseRecord,
} from '../src/engine.js';

const POLICY = `# Credential Exposure Response

## Scope
This policy applies to all production systems and to any contractor with access.

## Immediate actions
- Revoke credentials after exposure.
- Preserve evidence before remediation.
- Notify stakeholders within one hour.
- Rotate every key that touched the affected host.
- Do not delete logs.
- Never share the incident timeline outside the response channel.

## Review
Every incident requires a written review within five business days. The review must document the authorization chain, the containment boundary, and the evidence retention period. Escalate to governance if the scope crosses a trust boundary.

## Prohibited actions
- Do not retaliate.
- Do not contact the suspected party directly.
- Do not disclose the investigation to third parties.
`;

const REFLECTION = `Over time I have been trying to balance curiosity with caution. I notice that when I encounter a new idea I tend to overcomplicate it before I understand it. I think this is a habit I picked up early, and I wonder whether it costs me more than it gives me.

I keep returning to the same question: am I building the thing because it is useful, or because it is interesting to me? Looking back, I can see that the projects I finished were the ones where someone else needed them. The ones I abandoned were the ones only I wanted.

In hindsight I realize I have been treating rigor as a substitute for judgment. I am trying to be more honest about that. I find myself writing longer documents when I am less sure, which is probably backwards.
`;

const WITNESS = `I saw him take the phone from the table and he left quickly. Someone told me he took it because he believed it was his. Maybe he will return it tomorrow if he planned to keep it safe. She said he threatened her and then texted an apology later. I noticed the door was open when I arrived, and I heard raised voices from the hallway before that. He said nothing to me about it afterwards.`;

const record = (text) => ({
  screenshot_id: 'layer0-js',
  transcription: text,
  supplied_by: 'tester',
  source_claim: 'synthetic test sample',
});

const explained = (text) =>
  explain(parseRecord(record(text), { enforceMinimum: false }), {
    enforceMinimum: false,
  });

const patternNamed = (explanation, needle) => {
  const entry = explanation.both_sides.patterns.find((item) =>
    item.pattern.includes(needle),
  );
  return entry ? entry.observed_segments : 0;
};

test('directiveVerb reads imperatives and refuses lookalikes', () => {
  assert.equal(directiveVerb('Revoke credentials after exposure.'), 'revoke');
  assert.equal(directiveVerb('- Preserve evidence.'), 'preserve');
  assert.equal(directiveVerb('Do not delete logs.'), 'delete');
  assert.equal(directiveVerb("Don't delete logs."), 'delete');
  assert.equal(directiveVerb('Never share the timeline.'), 'share');
  // Past tense, noun phrase, and explicit actor are not directives.
  assert.equal(directiveVerb('Reported the incident to nobody.'), '');
  assert.equal(directiveVerb('Use of force was reported.'), '');
  assert.equal(directiveVerb('You must rotate keys.'), '');
});

test('isHeading recognises headings and not sentences', () => {
  assert.equal(isHeading('## Scope'), true);
  assert.equal(isHeading('IMMEDIATE ACTIONS'), true);
  assert.equal(isHeading('Immediate Actions'), true);
  assert.equal(isHeading('Every incident requires a written review.'), false);
});

test('a policy document suppresses agency and source readings', () => {
  const profile = classifyGenre(POLICY);
  assert.equal(profile.gates.source_provenance, 'suppressed');
  assert.equal(profile.gates.agency_omission, 'suppressed');
  assert.ok(profile.signals.imperative_lines >= 8);
});

test('policy explainer does not report blurred agency', () => {
  const result = explained(POLICY);
  assert.equal(patternNamed(result, 'blurred or unclear agency'), 0);
  assert.equal(patternNamed(result, 'information source could not be classified'), 0);
  assert.ok(patternNamed(result, 'stated as directives') >= 8);
  assert.ok(
    result.action_structure.join(' ').includes('this is a directive, not a narrated act'),
  );
});

test('an account still gets agency analysis', () => {
  const result = explained(WITNESS);
  assert.equal(result.document_genre.gates.agency_omission, 'applied');
  assert.ok(patternNamed(result, 'Heading lines') === 0);
});

test('a heading is not scored as an omitted actor or a source failure', () => {
  const withHeading = explained(`## Scope\n${WITNESS}`);
  const without = explained(WITNESS);
  assert.equal(
    patternNamed(withHeading, 'blurred or unclear agency'),
    patternNamed(without, 'blurred or unclear agency'),
  );
  assert.ok(patternNamed(withHeading, 'Heading lines') >= 1);
  assert.ok(
    withHeading.information_source.join(' ').includes('this is a heading, not a claim'),
  );
});

test('a mixed document is flagged and keeps per-segment gating', () => {
  const result = explained(`${REFLECTION}\n\n${POLICY}`);
  assert.equal(result.document_genre.mixed, true);
  assert.equal(result.document_genre.primary, 'reflection');
  assert.equal(result.document_genre.gates.agency_omission, 'applied');
  assert.ok(patternNamed(result, 'stated as directives') >= 8);
  assert.ok(
    patternNamed(result, 'blurred or unclear agency') <
      result.both_sides.total_segments / 2,
  );
});

test('parseRecord attaches the genre read', () => {
  const ingested = parseRecord(record(POLICY), { enforceMinimum: false });
  assert.equal(ingested.document_genre.primary, 'policy');
  const moods = ingested.segments.flatMap((segment) =>
    segment.annotations
      .filter((annotation) => annotation.category === 'clause_mood')
      .map((annotation) => annotation.value),
  );
  assert.ok(moods.includes('imperative'));
});

test('empty text is unclassified with every gate open', () => {
  const profile = classifyGenre('');
  assert.equal(profile.primary, 'unclassified');
  assert.deepEqual(profile.scores, []);
  assert.equal(profile.gates.source_provenance, 'applied');
});

test('a missing or unknown gate fails open, never silent suppression', () => {
  const ingested = parseRecord(record(POLICY), { enforceMinimum: false });
  delete ingested.document_genre.gates;
  const result = explain(ingested, { enforceMinimum: false });
  assert.ok(patternNamed(result, 'blurred or unclear agency') >= 1);

  const ingested2 = parseRecord(record(POLICY), { enforceMinimum: false });
  ingested2.document_genre.gates = { agency_omission: 'weird' };
  const result2 = explain(ingested2, { enforceMinimum: false });
  assert.ok(patternNamed(result2, 'blurred or unclear agency') >= 1);
});

test('the summary says source attribution was not applied', () => {
  const result = explained(POLICY);
  const inferred = result.summary.inferred.join(' ');
  assert.ok(inferred.includes('source attribution was not applied'));
  assert.ok(!inferred.includes('no source claim was observed in the wording'));
});
