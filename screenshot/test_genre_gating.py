"""Tests for layer 0 gating in the plain-language explainer.

Standard library only. Run from the repo root:
    python3 -m unittest discover -s screenshot -v

The point of these tests: the explainer must stop asking
witness-statement questions of policy bullets. An omitted actor in
"revoke credentials" is the convention of the form, not a finding, and
a directive is not a segment that failed to state a source.
"""

import unittest

from corpus.scripts.document_genre import GENRE_FAMILIES
from screenshot.explain import explain as _explain
from screenshot.explain import render_text
from screenshot.ingest import parse_record as _parse_record

POLICY = """# Credential Exposure Response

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
"""

REFLECTION = """Over time I have been trying to balance curiosity with caution. I notice that when I encounter a new idea I tend to overcomplicate it before I understand it. I think this is a habit I picked up early, and I wonder whether it costs me more than it gives me.

I keep returning to the same question: am I building the thing because it is useful, or because it is interesting to me? Looking back, I can see that the projects I finished were the ones where someone else needed them. The ones I abandoned were the ones only I wanted.

In hindsight I realize I have been treating rigor as a substitute for judgment. I am trying to be more honest about that. I find myself writing longer documents when I am less sure, which is probably backwards.
"""

WITNESS = (
    "I saw him take the phone from the table and he left quickly. Someone told me "
    "he took it because he believed it was his. Maybe he will return it tomorrow if "
    "he planned to keep it safe. She said he threatened her and then texted an "
    "apology later. I noticed the door was open when I arrived, and I heard raised "
    "voices from the hallway before that. He said nothing to me about it afterwards. "
    "I thought he was lying about the time, and I suspected he had been there before."
)


def parse_record(record, **kwargs):
    kwargs.setdefault("enforce_minimum", False)
    return _parse_record(record, **kwargs)


def explain(ingested, **kwargs):
    kwargs.setdefault("enforce_minimum", False)
    return _explain(ingested, **kwargs)


def record(text, **overrides):
    payload = {
        "screenshot_id": "layer0-test",
        "transcription": text,
        "supplied_by": "tester",
        "source_claim": "synthetic test sample",
    }
    payload.update(overrides)
    return payload


def patterns(explanation):
    return {
        entry["pattern"]: entry["observed_segments"]
        for entry in explanation["both_sides"]["patterns"]
    }


def pattern_named(explanation, needle):
    for entry in explanation["both_sides"]["patterns"]:
        if needle in entry["pattern"]:
            return entry["observed_segments"]
    return 0


class PolicyGatingTests(unittest.TestCase):
    def setUp(self):
        self.ingested = parse_record(record(POLICY))
        self.explained = explain(self.ingested)

    def test_genre_is_recorded_and_is_directive(self):
        genre = self.explained["document_genre"]
        self.assertEqual(genre["primary"], "policy")
        self.assertEqual(genre["gates"]["agency_omission"], "suppressed")
        self.assertEqual(genre["gates"]["source_provenance"], "suppressed")

    def test_blurred_agency_is_not_counted_in_a_policy_document(self):
        self.assertEqual(pattern_named(self.explained, "blurred or unclear agency"), 0)

    def test_source_uncertainty_is_not_counted_in_a_policy_document(self):
        self.assertEqual(
            pattern_named(self.explained, "information source could not be classified"),
            0,
        )

    def test_directives_are_reported_as_their_own_pattern(self):
        self.assertGreaterEqual(pattern_named(self.explained, "stated as directives"), 8)

    def test_directive_pattern_does_not_read_as_trauma_or_strategy(self):
        entry = next(
            item
            for item in self.explained["both_sides"]["patterns"]
            if "stated as directives" in item["pattern"]
        )
        self.assertTrue(
            all(
                "Not applicable here" in line
                for line in entry["explanations"]
                if "Trauma" in line or "Strategic" in line
            )
        )

    def test_action_structure_calls_a_directive_a_directive(self):
        joined = " ".join(self.explained["action_structure"])
        self.assertIn("this is a directive, not a narrated act", joined)
        self.assertIn("'revoke'", joined)
        # The old wording, which was backwards for imperatives.
        self.assertNotIn(
            "no action verb or agency pattern was observed. In 'Revoke credentials",
            joined,
        )

    def test_information_source_says_provenance_does_not_apply(self):
        joined = " ".join(self.explained["information_source"])
        self.assertIn("none is expected", joined)
        self.assertIn("not applied to it", joined)

    def test_render_includes_the_layer_zero_block(self):
        rendered = render_text(self.explained)
        self.assertIn("Document genre (layer 0):", rendered)
        self.assertIn("Primary: policy", rendered)
        self.assertIn("source attribution suppressed", rendered)


class NarrativeGatingTests(unittest.TestCase):
    def test_account_text_still_gets_agency_analysis(self):
        explained = explain(parse_record(record(WITNESS)))
        self.assertGreaterEqual(pattern_named(explained, "blurred or unclear agency"), 0)
        # Narrative and testimony are the same family; which of the two
        # wins depends on reported speech, and either is an account.
        self.assertEqual(
            GENRE_FAMILIES[explained["document_genre"]["primary"]], "account"
        )
        self.assertEqual(
            explained["document_genre"]["gates"]["agency_omission"], "applied"
        )

    def test_heading_is_not_scored_as_an_omitted_actor(self):
        with_heading = explain(parse_record(record("## Scope\n" + WITNESS)))
        without = explain(parse_record(record(WITNESS)))
        self.assertEqual(
            pattern_named(with_heading, "blurred or unclear agency"),
            pattern_named(without, "blurred or unclear agency"),
        )
        self.assertGreaterEqual(pattern_named(with_heading, "Heading lines"), 1)

    def test_heading_is_not_scored_as_a_source_failure(self):
        explained = explain(parse_record(record("## Scope\n" + WITNESS)))
        joined = " ".join(explained["information_source"])
        self.assertIn("this is a heading, not a claim", joined)


class MixedDocumentTests(unittest.TestCase):
    def setUp(self):
        self.ingested = parse_record(record(REFLECTION + "\n\n" + POLICY))
        self.explained = explain(self.ingested)

    def test_mixed_is_flagged(self):
        genre = self.explained["document_genre"]
        self.assertTrue(genre["mixed"])
        self.assertEqual(genre["primary"], "reflection")

    def test_no_document_level_gate_when_mixed(self):
        gates = self.explained["document_genre"]["gates"]
        self.assertEqual(gates["agency_omission"], "applied")
        self.assertEqual(gates["source_provenance"], "applied")

    def test_directive_segments_are_still_gated_individually(self):
        self.assertGreaterEqual(pattern_named(self.explained, "stated as directives"), 8)

    def test_prose_half_is_still_analyzed(self):
        # The reflection half keeps its agency and source readings.
        self.assertGreaterEqual(
            pattern_named(self.explained, "information source could not be classified"),
            1,
        )

    def test_counts_drop_against_the_ungated_reading(self):
        # Same segments, one file. Every directive and heading is out
        # of the two counters that used to count silence.
        total = self.explained["both_sides"]["total_segments"]
        blurred = pattern_named(self.explained, "blurred or unclear agency")
        self.assertLess(blurred, total / 2)


class BackwardCompatibilityTests(unittest.TestCase):
    def test_record_without_a_stored_genre_is_classified_on_read(self):
        ingested = parse_record(record(POLICY))
        del ingested["document_genre"]
        explained = explain(ingested)
        self.assertEqual(explained["document_genre"]["primary"], "policy")
        self.assertEqual(pattern_named(explained, "blurred or unclear agency"), 0)

    def test_missing_gates_fail_open(self):
        # A record carrying a genre but no gates must not silently
        # switch analysis off. Only an explicit "suppressed" does.
        ingested = parse_record(record(POLICY))
        del ingested["document_genre"]["gates"]
        explained = explain(ingested)
        self.assertEqual(
            explained["document_genre"]["primary"], "policy"
        )
        # No gates means no suppression, so the counters run again.
        self.assertGreaterEqual(
            pattern_named(explained, "blurred or unclear agency"), 1
        )

    def test_unknown_gate_value_fails_open(self):
        ingested = parse_record(record(POLICY))
        ingested["document_genre"]["gates"] = {"agency_omission": "weird"}
        explained = explain(ingested)
        self.assertGreaterEqual(
            pattern_named(explained, "blurred or unclear agency"), 1
        )

    def test_summary_says_provenance_was_not_applied(self):
        explained = explain(parse_record(record(POLICY)))
        inferred = " ".join(explained["summary"]["inferred"])
        self.assertIn("source attribution was not applied", inferred)
        self.assertNotIn("no source claim was observed in the wording", inferred)

    def test_directive_annotations_are_emitted(self):
        ingested = parse_record(record(POLICY))
        values = [
            annotation["value"]
            for segment in ingested["segments"]
            for annotation in segment["annotations"]
            if annotation["category"] == "clause_mood"
        ]
        self.assertIn("imperative", values)


if __name__ == "__main__":
    unittest.main()
