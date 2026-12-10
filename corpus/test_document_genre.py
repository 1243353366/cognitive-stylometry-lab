"""Tests for layer 0: document genre classification.

Standard library only. Run from the repo root:
    python3 -m unittest discover -s corpus -v

These tests pin the two things that matter about layer 0: the surface
read (imperative detection, headings, mixed blocks) and the gates that
follow from it. They do not and cannot test whether the genre labels
are *correct* in any validated sense — no labelled corpus was used to
build them, and none of this is calibrated.
"""

import unittest

from corpus.scripts.document_genre import (
    GENRE_FAMILIES,
    GENRE_TYPES,
    classify_genre,
    directive_verb,
    is_heading,
)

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
    "voices from the hallway before that. He said nothing to me about it afterwards."
)


class DirectiveVerbTests(unittest.TestCase):
    def test_plain_imperative(self):
        self.assertEqual(directive_verb("Revoke credentials after exposure."), "revoke")

    def test_bullet_marker_stripped(self):
        self.assertEqual(directive_verb("- Revoke credentials."), "revoke")

    def test_numbered_marker_stripped(self):
        self.assertEqual(directive_verb("1. Preserve evidence."), "preserve")

    def test_negated_imperative_uses_the_head_verb(self):
        self.assertEqual(directive_verb("Do not delete logs."), "delete")
        self.assertEqual(directive_verb("Don't delete logs."), "delete")
        self.assertEqual(directive_verb("Never share the timeline."), "share")
        self.assertEqual(directive_verb("Always log the decision."), "log")

    def test_past_tense_is_not_a_directive(self):
        # "reported" is not "report": a narrative does not trip the
        # imperative detector.
        self.assertEqual(directive_verb("Reported the incident to nobody."), "")

    def test_noun_phrase_guarded(self):
        # "use of force" is a noun phrase, not an instruction.
        self.assertEqual(directive_verb("Use of force was reported."), "")

    def test_pronoun_subject_is_not_actor_omission(self):
        # "You must rotate keys" names the actor, so it is not an
        # actor-omitted directive.
        self.assertEqual(directive_verb("You must rotate keys."), "")

    def test_narrative_sentence_is_not_a_directive(self):
        self.assertEqual(directive_verb("I saw him take the phone."), "")


class HeadingTests(unittest.TestCase):
    def test_markdown_heading(self):
        self.assertTrue(is_heading("## Scope"))
        self.assertTrue(is_heading("# Credential Exposure Response"))

    def test_all_caps_line(self):
        self.assertTrue(is_heading("IMMEDIATE ACTIONS"))

    def test_title_case_line(self):
        self.assertTrue(is_heading("Immediate Actions"))

    def test_sentence_is_not_a_heading(self):
        self.assertFalse(is_heading("Every incident requires a written review."))

    def test_long_line_is_not_a_heading(self):
        self.assertFalse(
            is_heading(
                "This policy applies to all production systems and to any "
                "contractor with access"
            )
        )


class ClassificationTests(unittest.TestCase):
    def test_policy_document_is_directive(self):
        profile = classify_genre(POLICY)
        self.assertEqual(GENRE_FAMILIES[profile["primary"]], "directive")
        self.assertEqual(profile["gates"]["source_provenance"], "suppressed")
        self.assertEqual(profile["gates"]["agency_omission"], "suppressed")
        self.assertEqual(profile["gates"]["imperative_action"], "applied")

    def test_policy_signals_count_directives_and_headings(self):
        profile = classify_genre(POLICY)
        signals = profile["signals"]
        self.assertGreaterEqual(signals["imperative_lines"], 8)
        self.assertGreaterEqual(signals["heading_lines"], 4)
        self.assertGreaterEqual(signals["bullet_lines"], 8)

    def test_reflection_is_not_mixed(self):
        profile = classify_genre(REFLECTION)
        self.assertEqual(profile["primary"], "reflection")
        self.assertFalse(profile["mixed"])
        self.assertEqual(profile["gates"]["source_provenance"], "applied")

    def test_witness_statement_reads_as_an_account(self):
        profile = classify_genre(WITNESS)
        self.assertEqual(GENRE_FAMILIES[profile["primary"]], "account")
        self.assertEqual(profile["gates"]["agency_omission"], "applied")

    def test_mixed_document_is_detected_by_blocks(self):
        profile = classify_genre(REFLECTION + "\n\n" + POLICY)
        self.assertTrue(profile["mixed"])
        families = {GENRE_FAMILIES[block["primary"]] for block in profile["blocks"]}
        self.assertGreaterEqual(len(families), 2)
        # A mixed document gets no document-level gate: the parts
        # disagree, so gating falls to the per-segment check.
        self.assertEqual(profile["gates"]["source_provenance"], "applied")
        self.assertEqual(profile["gates"]["agency_omission"], "applied")

    def test_mixed_primary_follows_most_of_the_text(self):
        # Reflection is the longer half, so it is the primary reading
        # even though the directive cues are denser per word.
        profile = classify_genre(REFLECTION + "\n\n" + POLICY)
        self.assertEqual(profile["primary"], "reflection")
        self.assertEqual(profile["confidence"], "moderate")

    def test_empty_text_is_unclassified_with_open_gates(self):
        profile = classify_genre("")
        self.assertEqual(profile["primary"], "unclassified")
        self.assertEqual(profile["scores"], [])
        self.assertEqual(profile["gates"]["source_provenance"], "applied")
        self.assertEqual(profile["gates"]["agency_omission"], "applied")

    def test_scores_are_sorted_and_in_range(self):
        profile = classify_genre(POLICY)
        scores = [entry["score"] for entry in profile["scores"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for score in scores:
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)
        for entry in profile["scores"]:
            self.assertIn(entry["genre"], GENRE_TYPES)

    def test_deterministic(self):
        self.assertEqual(classify_genre(POLICY), classify_genre(POLICY))

    def test_notes_never_claim_anything_about_the_writer(self):
        for text in (POLICY, REFLECTION, WITNESS, REFLECTION + "\n\n" + POLICY):
            profile = classify_genre(text)
            joined = " ".join(profile["notes"]).lower()
            self.assertIn("property of a text", joined)
            for forbidden in ("the writer is", "personality", "diagnos"):
                self.assertNotIn(forbidden, joined)


if __name__ == "__main__":
    unittest.main()
