"""Stylometry layer: action verbs + pronoun distancing.

Synthetic examples only. Pins: observed counts, third-person-action
segments, directive genre not assessed, and the absence of any
distancing/deception/credibility score.
"""
import unittest

from corpus.scripts.annotate import annotate_segment
from screenshot.explain import _stylometry_layer, explain, render_text
from screenshot.ingest import parse_record


def _segment(text):
    return {"text": text, "annotations": annotate_segment(text)}


class AnnotatorLayerTest(unittest.TestCase):
    def test_pronoun_classes_and_contractions(self):
        anns = annotate_segment("I'm sure he told her it was mine.")
        values = [a["value"] for a in anns
                  if a["category"] == "pronoun_reference"]
        self.assertIn("first_person_singular:i'm", values)
        self.assertIn("third_person:he", values)
        self.assertIn("third_person:her", values)
        self.assertIn("impersonal:it", values)
        self.assertIn("first_person_singular:mine", values)

    def test_verb_abstraction_levels(self):
        anns = annotate_segment("He struck the table, threatened her, "
                                "and believed it.")
        values = [a["value"] for a in anns
                  if a["category"] == "verb_abstraction"]
        self.assertIn("descriptive_action:struck", values)
        self.assertIn("interpretive_action:threatened", values)
        self.assertIn("state:believed", values)


class StylometryLayerTest(unittest.TestCase):
    def test_synthetic_third_person_action_extreme(self):
        # Synthetic: maximal third-person action, zero first-person.
        # The layer reports counts and selects no explanation.
        prose = [_segment("He entered the room."),
                 _segment("He took the phone."),
                 _segment("She followed him.")]
        layer = _stylometry_layer(prose, directive_family=False)
        observed = layer["observed"]
        self.assertEqual(observed["third_person_action_segments"], 3)
        self.assertEqual(
            observed["first_person_singular_share_of_pronouns"], 0.0)
        self.assertGreater(
            observed["third_person_share_of_pronouns"], 0.8)
        joined = " ".join(layer["inferred"] + layer["unknown"]).lower()
        self.assertIn("fictional", joined)
        self.assertIn("emotion regulation", joined)
        self.assertIn("not estimated", joined)

    def test_directive_genre_not_assessed(self):
        layer = _stylometry_layer([_segment("Rotate credentials.")],
                                  directive_family=True)
        self.assertEqual(layer["status"], "not_assessed")
        self.assertIsNone(layer["observed"])

    def test_no_score_keys_anywhere(self):
        text = ("I saw him enter the room and I felt afraid. " * 30)
        record = {"screenshot_id": "synthetic-1", "transcription": text}
        explained = explain(parse_record(record))
        layer = explained["writing_profile"]["stylometry_layer"]
        blob = str(layer).lower()
        for banned in ("distancing_score", "deception_score",
                       "credibility_score", "diagnosis_score", "risk_score"):
            self.assertNotIn(banned, blob)
        self.assertIn("Stylometry layer", render_text(explained))


    def test_apostrophe_styles_agree(self):
        straight = annotate_segment("'I'm sure he's here and it's mine.'")
        curly = annotate_segment("\u201cI\u2019m sure he\u2019s here "
                                 "and it\u2019s mine.\u201d")
        def pronouns(anns):
            return sorted(a["value"] for a in anns
                          if a["category"] == "pronoun_reference")
        self.assertEqual(pronouns(straight), pronouns(curly))
        self.assertIn("impersonal:it's", pronouns(straight))

    def test_share_rounding_tie_half_even(self):
        # 1/160 = 0.00625 exactly: half-even gives 0.0062 in both
        # engines (integer arithmetic, not binary float round()).
        prose = [_segment("I saw the room today.")]
        prose += [_segment("He entered the room.")] * 159
        layer = _stylometry_layer(prose, directive_family=False)
        self.assertEqual(
            layer["observed"]["first_person_singular_share_of_pronouns"],
            0.0062)

    def test_directive_genre_end_to_end_not_assessed(self):
        text = ("Rotate credentials every ninety days. "
                "Revoke access when staff leave. "
                "Never share passwords with anyone. ") * 15
        explained = explain(parse_record(
            {"screenshot_id": "synthetic-policy", "transcription": text}))
        layer = explained["writing_profile"]["stylometry_layer"]
        self.assertEqual(layer["status"], "not_assessed")


if __name__ == "__main__":
    unittest.main()
