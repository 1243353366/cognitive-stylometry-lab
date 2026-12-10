"""Tests for screenshot ingestion and the plain-language explainer."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from screenshot.explain import compare as _compare
from screenshot.explain import explain as _explain
from screenshot.explain import render_text
from screenshot.ingest import (
    MIN_SAMPLE_WORDS,
    SAMPLE_TOO_SHORT_MESSAGE,
    best_evidence_tier,
    count_words,
)
from screenshot.ingest import parse_record as _parse_record


# The 200-word minimum is enforced by default in the tool. These
# unit fixtures are deliberately short synthetic samples that test
# segment-level behaviour, so they use the documented explicit
# opt-out; MinimumSampleTests below exercises the real default.
def parse_record(*args, **kwargs):
    kwargs.setdefault("enforce_minimum", False)
    return _parse_record(*args, **kwargs)


def explain(*args, **kwargs):
    kwargs.setdefault("enforce_minimum", False)
    return _explain(*args, **kwargs)


def compare(*args, **kwargs):
    kwargs.setdefault("enforce_minimum", False)
    return _compare(*args, **kwargs)

REPO = Path(__file__).resolve().parent.parent

FIRST_ACCOUNT = "I saw him take the phone from the table."
RETELLING = "Someone told me he took the phone."


def record(**overrides):
    base = {
        "screenshot_id": "SHOT-001",
        "supplied_by": "reader",
        "supplied_at": "2026-12-07",
        "transcription": FIRST_ACCOUNT,
        "source_claim": "screenshot of a message",
        "has_metadata": False,
        "is_cropped": False,
        "original_available": False,
        "full_context": False,
    }
    base.update(overrides)
    return base


class TierTests(unittest.TestCase):
    def test_tier_0_no_text_no_hash(self):
        tier = best_evidence_tier({"transcription": "", "file_hash": ""})
        self.assertEqual(tier["tier"], 0)

    def test_tier_1_screenshot_only(self):
        tier = best_evidence_tier(record())
        self.assertEqual(tier["tier"], 1)

    def test_tier_2_original_available(self):
        tier = best_evidence_tier(record(original_available=True))
        self.assertEqual(tier["tier"], 2)

    def test_tier_3_full_record(self):
        tier = best_evidence_tier(record(
            original_available=True, has_metadata=True, full_context=True
        ))
        self.assertEqual(tier["tier"], 3)

    def test_hearsay_flag_is_a_flag_not_a_finding(self):
        tier = best_evidence_tier(record(transcription='He said "I did it."'))
        self.assertTrue(tier["hearsay_flag"])
        self.assertIn("Not a finding", tier["hearsay_note"])


class ParseTests(unittest.TestCase):
    def test_missing_fields_are_reported_not_filled_in(self):
        ingested = parse_record({"screenshot_id": "SHOT-002"})
        self.assertIn("transcription", ingested["missing"])
        self.assertIn("supplied_by", ingested["missing"])
        self.assertIn("source_claim", ingested["missing"])

    def test_transcription_preserved_verbatim_and_labelled_as_supplied(self):
        ingested = parse_record(record())
        self.assertEqual(ingested["transcription"], FIRST_ACCOUNT)
        self.assertIn("no OCR", ingested["transcription_source"])

    def test_hash_computed_from_image_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "shot.png"
            image.write_bytes(b"fake image bytes")
            ingested = parse_record(
                record(image_path="shot.png"), base_dir=Path(tmp)
            )
            self.assertEqual(
                ingested["file_hash"],
                hashlib.sha256(b"fake image bytes").hexdigest(),
            )

    def test_missing_image_file_flagged_not_crashed(self):
        ingested = parse_record(record(image_path="no-such-file.png"))
        self.assertTrue(ingested["image_missing"])
        self.assertTrue(any("not found" in m for m in ingested["missing"]))

    def test_causation_shaped_record_scores_by_its_tier_not_zero(self):
        causation_record = {
            "screenshot_id": "SHOT-C",
            "text": FIRST_ACCOUNT,
            "sha256": "abc123",
        }
        ingested = parse_record(causation_record)
        self.assertEqual(ingested["transcription"], FIRST_ACCOUNT)
        self.assertEqual(ingested["best_evidence"]["tier"], 1)
        self.assertEqual(ingested["file_hash"], "abc123")
        self.assertEqual(
            ingested["file_hash_source"],
            "as supplied by the caller — not checked against a file",
        )

    def test_blank_transcription_counts_as_missing(self):
        ingested = parse_record(record(transcription=""))
        self.assertIn("transcription is empty", ingested["missing"])
        self.assertEqual(ingested["best_evidence"]["tier"], 0)

    def test_blank_screenshot_id_counts_as_missing(self):
        ingested = parse_record(record(screenshot_id=""))
        self.assertIn("screenshot_id", ingested["missing"])

    def test_no_authenticity_claim(self):
        ingested = parse_record(record(
            original_available=True, has_metadata=True, full_context=True
        ))
        self.assertIn("No authenticity claim", ingested["authenticity"])

    def test_annotations_run_on_supplied_text(self):
        ingested = parse_record(record())
        self.assertEqual(len(ingested["segments"]), 1)
        categories = {
            ann["category"] for ann in ingested["segments"][0]["annotations"]
        }
        self.assertIn("source_attribution", categories)
        values = {
            ann["value"]
            for ann in ingested["segments"][0]["annotations"]
            if ann["category"] == "source_attribution"
        }
        self.assertIn("firsthand claimed", values)
        evidential = {
            ann["value"]
            for ann in ingested["segments"][0]["annotations"]
            if ann["category"] == "evidential_status"
        }
        self.assertEqual(evidential, {"unavailable"})


class ExplainerTests(unittest.TestCase):
    def _explained(self, **overrides):
        return explain(parse_record(record(**overrides)))

    def test_seven_sections_present(self):
        explained = self._explained()
        for section in (
            "original_statement", "action_structure", "information_source",
            "evidence", "narrative_changes", "uncertainty", "next_steps",
        ):
            self.assertIn(section, explained)
            self.assertIsInstance(explained[section], list)

    def test_principle_is_verbatim(self):
        explained = self._explained()
        self.assertEqual(
            explained["principle"],
            "Help people understand what was said, what is known, "
            "what is inferred, and what remains unknown.",
        )

    def test_original_statement_quotes_the_transcription(self):
        explained = self._explained()
        self.assertEqual(explained["original_statement"], [FIRST_ACCOUNT])

    def test_information_source_keeps_firsthand_and_hearsay_distinct(self):
        explained = self._explained()
        joined = " ".join(explained["information_source"])
        self.assertIn("firsthand claimed", joined)

    def test_evidence_says_nothing_independently_supports_or_disputes(self):
        explained = self._explained()
        joined = " ".join(explained["evidence"])
        self.assertIn("Nothing in this record independently supports or disputes", joined)
        self.assertIn("unavailable", joined)

    def test_single_record_has_no_narrative_changes_to_show(self):
        explained = self._explained()
        self.assertTrue(any("Only one account" in item for item in explained["narrative_changes"]))

    def test_uncertainty_labels_what_is_unknown(self):
        explained = self._explained()
        joined = " ".join(explained["uncertainty"])
        self.assertIn("Whether the transcription matches", joined)
        self.assertIn("Whether the screenshot is genuine", joined)
        self.assertIn("Whether the claims in the text are true", joined)

    def test_next_steps_point_to_human_support_not_classification(self):
        explained = self._explained()
        joined = " ".join(explained["next_steps"])
        self.assertIn("human support", joined)
        self.assertIn("Ask the person who wrote it", joined)

    def test_rendered_text_states_limits_and_guardrail(self):
        text = render_text(self._explained())
        self.assertIn("does not decide what is true", text)
        self.assertIn("does not diagnose", text)
        self.assertIn("does not assign credibility", text)
        self.assertIn("never produce a credibility score", text)
        for heading in (
            "Original statement:", "Action structure:", "Information source:",
            "Evidence:", "Narrative changes:", "Uncertainty:", "Next steps:",
        ):
            self.assertIn(heading, text)

    def test_rendered_text_contains_no_numeric_score(self):
        text = render_text(self._explained())
        self.assertNotIn("%", text)
        for phrase in ("is lying", "is dangerous", "is mentally ill", "is trustworthy"):
            self.assertNotIn(phrase, text)

    def test_verbs_rendered_in_plain_words_not_codes(self):
        text = render_text(self._explained())
        self.assertNotIn("perception:saw", text)
        self.assertIn("a perception verb, 'saw'", text)

    def test_evidence_states_labels_are_low_confidence_demo_output(self):
        text = render_text(self._explained())
        self.assertIn("rule-based demo labels at low confidence", text)

    def test_next_steps_carry_support_resources(self):
        text = render_text(self._explained())
        self.assertIn("988", text)
        self.assertIn("911", text)
        self.assertIn("harm-communication.md", text)

    def test_malformed_tier_fails_readably_not_with_traceback(self):
        with self.assertRaises(ValueError):
            explain({"screenshot_id": "X", "best_evidence": {"tier": None}})
        with self.assertRaises(ValueError):
            explain({"screenshot_id": "X", "best_evidence": {"tier": "1"}})

    def test_missing_id_renders_fallback_heading(self):
        explained = explain(parse_record(record(screenshot_id="")))
        text = render_text(explained)
        self.assertIn("Record (no id supplied)", text)
        self.assertNotIn("Record None", text)

    def test_supplied_only_hash_labelled_as_supplied(self):
        explained = explain(parse_record(record()))
        text = render_text(explained)
        self.assertIn("No image file hash was supplied or computed.", text)
        explained = explain(parse_record(
            {"screenshot_id": "S", "transcription": FIRST_ACCOUNT, "file_hash": "abc123"}
        ))
        text = render_text(explained)
        self.assertIn("as supplied by the caller", text)

    def test_public_output_does_not_expose_computed_stylometry(self):
        text = render_text(self._explained())
        self.assertNotIn("type_token_ratio", text)
        self.assertNotIn("function_word_share", text)


class CompareTests(unittest.TestCase):
    def test_source_claim_change_is_reported_as_difference_not_deception(self):
        first = parse_record(record(screenshot_id="SHOT-001", transcription=FIRST_ACCOUNT))
        second = parse_record(record(screenshot_id="SHOT-002", transcription=RETELLING))
        result = compare(first, second)
        joined = " ".join(result["narrative_changes"])
        self.assertIn("source claim changed", joined)
        self.assertIn("not evidence that either version is true or false", joined)
        self.assertNotIn("lying", joined)

    def test_identical_records_show_no_change(self):
        first = parse_record(record(screenshot_id="SHOT-001", transcription=FIRST_ACCOUNT))
        second = parse_record(record(screenshot_id="SHOT-002", transcription=FIRST_ACCOUNT))
        result = compare(first, second)
        self.assertTrue(any("no change" in item for item in result["narrative_changes"]))

    def test_unmatched_segments_are_listed_not_dropped(self):
        first = parse_record(record(
            screenshot_id="SHOT-001",
            transcription=FIRST_ACCOUNT + " " + RETELLING,
        ))
        second = parse_record(record(screenshot_id="SHOT-002", transcription=RETELLING))
        result = compare(first, second)
        joined = " ".join(result["narrative_changes"])
        self.assertIn("Present in the first account but not the second", joined)
        self.assertIn(RETELLING, joined)

    def test_different_event_ids_warn(self):
        first = parse_record(record(
            screenshot_id="SHOT-001", transcription=FIRST_ACCOUNT, event_id="EVT-001",
        ))
        second = parse_record(record(
            screenshot_id="SHOT-002", transcription=RETELLING, event_id="EVT-002",
        ))
        result = compare(first, second)
        joined = " ".join(result["narrative_changes"])
        self.assertIn("different events", joined)

    def test_empty_comparison_renders_fallback(self):
        from screenshot.explain import render_comparison_text
        result = compare(
            parse_record({"screenshot_id": "A", "transcription": ""}),
            parse_record({"screenshot_id": "B", "transcription": ""}),
        )
        text = render_comparison_text(result)
        self.assertIn("Nothing to show here.", text)

    def test_render_with_partial_dict_does_not_raise(self):
        from screenshot.explain import render_comparison_text
        text = render_text({"screenshot_id": "X"})
        self.assertIn("Record X", text)
        text = render_comparison_text({"first_id": "A", "second_id": "B"})
        self.assertIn("Narrative changes: A → B", text)


class InferenceLabellingTests(unittest.TestCase):
    def test_wording_readings_are_marked_inferred(self):
        explained = explain(parse_record(record()))
        joined = " ".join(explained["action_structure"] + explained["information_source"])
        self.assertIn("Inferred, not established", joined)

    def test_no_annotator_jargon_in_plain_language_output(self):
        explained = explain(parse_record(record(transcription="Hello.")))
        text = render_text(explained)
        self.assertNotIn("unspecified", text)
        self.assertNotIn("presented as unknown", text)
        self.assertIn("no action verb or agency pattern was observed", text)
        self.assertIn("no source claim was observed", text)


class SummaryTests(unittest.TestCase):
    def test_summary_buckets_in_principle_order(self):
        explained = explain(parse_record(record()))
        summary = explained["summary"]
        self.assertEqual(
            list(summary), ["method", "said", "known", "inferred", "unknown"]
        )
        self.assertIn(FIRST_ACCOUNT, summary["said"])
        self.assertTrue(any("tier" in item.lower() for item in summary["known"]))
        self.assertTrue(
            all(item.startswith("Inferred, not established") for item in summary["inferred"])
        )
        self.assertTrue(any("true" in item for item in summary["unknown"]))

    def test_summary_method_labelled_rule_based_not_ai(self):
        summary = explain(parse_record(record()))["summary"]
        self.assertIn("Rule-based template summary", summary["method"])
        self.assertIn("not a language model and not AI", summary["method"])
        self.assertIn("adds no new knowledge", summary["method"])

    def test_hearsay_summary_known_does_not_claim_event(self):
        explained = explain(parse_record(record(transcription=RETELLING)))
        summary = explained["summary"]
        known = " ".join(summary["known"])
        self.assertNotIn("took the phone", known)
        self.assertIn("Nothing in this record independently supports", known)
        inferred = " ".join(summary["inferred"])
        self.assertIn("hearsay claimed", inferred)

    def test_empty_transcription_summary(self):
        explained = explain(parse_record(record(transcription="")))
        summary = explained["summary"]
        self.assertIn("No transcription segments", summary["said"][0])
        self.assertTrue(summary["unknown"])

    def test_malformed_record_still_fails_readably(self):
        with self.assertRaises(ValueError):
            explain({"screenshot_id": "X", "best_evidence": {"tier": "1"}})
        with self.assertRaises(ValueError):
            explain("not a dict")

    def test_crisis_content_gets_support_not_classification(self):
        text = "I don't want to be here anymore. Nobody would miss me."
        explained = explain(parse_record(record(transcription=text)))
        rendered = render_text(explained)
        self.assertIn("988", rendered)
        self.assertIn("911", rendered)
        # The guardrail governs the tool's own wording; "said" quotes
        # the transcription verbatim and is excluded on purpose.
        summary_text = " ".join(
            item
            for key in ("known", "inferred", "unknown")
            for item in explained["summary"][key]
        ).lower()
        for banned in ("suicidal", "mentally ill", "dangerous", "credibility score"):
            self.assertNotIn(banned, summary_text)

    def test_summary_has_no_score_or_classification(self):
        explained = explain(parse_record(record()))
        summary = explained["summary"]
        for key in ("known", "inferred", "unknown"):
            for item in summary[key]:
                self.assertNotRegex(item, r"\b\d+(\.\d+)?%")
                self.assertNotIn("is lying", item)
                self.assertNotIn("is trustworthy", item)


    def test_caller_claims_quoted_not_spoken_as_known(self):
        explained = explain(
            parse_record(
                record(
                    source_claim="verified police evidence that he stole it",
                    supplied_by="the court",
                )
            )
        )
        known = " ".join(explained["summary"]["known"])
        self.assertIn("'verified police evidence that he stole it'", known)
        self.assertIn("'the court'", known)
        self.assertIn("as supplied, not verified", known)
        self.assertNotIn("supplied as verified", known)

    def test_mixed_source_aggregation_keeps_segment_scope(self):
        text = "Someone told me he took it. I saw him leave. Maybe he will return."
        explained = explain(parse_record(record(transcription=text)))
        inferred = " ".join(explained["summary"]["inferred"])
        self.assertIn("across the segments", inferred)
        self.assertIn("which segment carries which claim", inferred)
        self.assertIn("not the whole account", inferred)

    def test_summary_carries_support_pointer(self):
        summary = explain(parse_record(record()))["summary"]
        unknown = " ".join(summary["unknown"])
        self.assertIn("988", unknown)
        self.assertIn("911", unknown)

    def test_hash_mismatch_flagged_in_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "shot.png"
            image.write_bytes(b"fake image bytes")
            ingested = parse_record(
                record(image_path="shot.png", file_hash="0" * 64),
                base_dir=Path(tmp),
            )
        summary = explain(ingested)["summary"]
        self.assertIn("does not match", " ".join(summary["known"]))

    def test_malformed_shapes_fail_readably(self):
        with self.assertRaises(ValueError):
            explain({"segments": "not a list", "best_evidence": {"tier": 1}})
        with self.assertRaises(ValueError):
            explain({"segments": ["not a dict"], "best_evidence": {"tier": 1}})
        with self.assertRaises(ValueError):
            explain({"segments": [], "best_evidence": "not a dict"})

    def test_render_puts_summary_before_seven_sections(self):
        rendered = render_text(explain(parse_record(record())))
        self.assertLess(rendered.index("Summary:"), rendered.index("Original statement:"))
        for label in (
            "What was said:",
            "What is known:",
            "What is inferred:",
            "What remains unknown:",
        ):
            self.assertIn(label, rendered)


class MinimumSampleTests(unittest.TestCase):
    def words(self, n):
        return " ".join(["word"] * n)

    def test_exact_message_and_minimum(self):
        self.assertEqual(MIN_SAMPLE_WORDS, 200)
        self.assertEqual(
            SAMPLE_TOO_SHORT_MESSAGE,
            "we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger.",
        )

    def test_199_words_rejected_200_runs(self):
        with self.assertRaises(ValueError) as caught:
            _parse_record(record(transcription=self.words(199)))
        self.assertEqual(str(caught.exception), SAMPLE_TOO_SHORT_MESSAGE)
        ingested = _parse_record(record(transcription=self.words(200)))
        self.assertEqual(ingested["word_count"], 200)
        explained = _explain(ingested)
        self.assertIn("summary", explained)

    def test_empty_and_whitespace_rejected(self):
        for text in ("", "   \n\t  ", "— … !!!"):
            with self.assertRaises(ValueError):
                _parse_record(record(transcription=text))

    def test_explain_and_compare_enforce_on_ingested(self):
        short = parse_record(record())  # fixture opt-out
        with self.assertRaises(ValueError) as caught:
            _explain(short)
        self.assertEqual(str(caught.exception), SAMPLE_TOO_SHORT_MESSAGE)
        long = _parse_record(record(transcription=self.words(200)))
        with self.assertRaises(ValueError):
            _compare(long, short)

    def test_non_text_transcription_rejected_not_stringified(self):
        with self.assertRaises(ValueError):
            _parse_record(record(transcription=["word"] * 200))

    def test_word_counting_definition(self):
        # Whitespace tokens with a letter or digit: hyphenated = 1,
        # numbers count, punctuation-only does not.
        self.assertEqual(count_words("well-known fact"), 2)
        self.assertEqual(count_words("in 2026, 3 times"), 4)
        self.assertEqual(count_words("hello — world … !"), 2)
        self.assertEqual(count_words("don't stop"), 2)
        self.assertEqual(count_words("café naïve"), 2)
        self.assertEqual(count_words(""), 0)


if __name__ == "__main__":
    unittest.main()


class BothSidesTests(unittest.TestCase):
    def _analysis(self):
        text = (
            "Someone said he definitely took the phone from the table. "
            "I thought she planned to leave before anyone noticed it. "
            "The gate was left open. "
        ) * 12
        ingested = parse_record(
            {"screenshot_id": "BS-1", "transcription": text}
        )
        return explain(ingested)

    def test_both_sides_present_with_three_explanations_each(self):
        analysis = self._analysis()
        patterns = analysis["both_sides"]["patterns"]
        self.assertTrue(patterns)
        for entry in patterns:
            self.assertEqual(len(entry["explanations"]), 3)
            self.assertTrue(entry["explanations"][0].startswith("Ordinary causes"))
            self.assertTrue(entry["explanations"][1].startswith("Trauma-consistent"))
            self.assertTrue(entry["explanations"][2].startswith("Strategic-consistent"))
            self.assertIn("discriminate", entry["discriminating_context"])

    def test_probability_only_calibrated_pattern_attribution(self):
        analysis = self._analysis()
        rendered = render_text(analysis)
        self.assertIn("Both sides — competing explanations, not a verdict", rendered)
        self.assertIn("source attribution accuracy 0.650", rendered)
        self.assertIn("no probability here about deception", rendered)
        self.assertIn("This is not a diagnosis", rendered)
        lowered = rendered.lower()
        for banned in (
            "probability of lying",
            "probability of trauma",
            "credibility score:",
            "likely lying",
            "likely traumatised",
            "likely traumatized",
        ):
            self.assertNotIn(banned, lowered)

    def test_seven_sections_and_buckets_intact(self):
        analysis = self._analysis()
        for key in (
            "original_statement", "action_structure", "information_source",
            "evidence", "narrative_changes", "uncertainty", "next_steps",
        ):
            self.assertIn(key, analysis)
        for key in ("said", "known", "inferred", "unknown"):
            self.assertIn(key, analysis["summary"])


    def test_strong_pattern_never_upgrades_inferred_to_known(self):
        # Aadi's named failure mode: a sample saturated with every
        # pattern must still keep explanation content inferred or
        # unknown, with probability only on pattern attribution.
        text = (
            "Someone said he definitely stole it and she told me he "
            "planned it. I thought he deliberately hid the letter. "
            "The door was forced. Mistakes were made. He ran. "
            "She ran. Nobody saw. Everybody knew. "
        ) * 10
        ingested = _parse_record(
            {"screenshot_id": "BS-STRONG", "transcription": text}
        )
        analysis = _explain(ingested)
        known = " ".join(analysis["summary"]["known"]).lower()
        for upgrade in ("trauma", "decept", "lying", "strategic"):
            self.assertNotIn(upgrade, known)
        rendered = render_text(analysis)
        self.assertIn("not a verdict", rendered)
        self.assertIn("source attribution accuracy 0.650", rendered)
        for entry in analysis["both_sides"]["patterns"]:
            self.assertEqual(len(entry["explanations"]), 3)


class WritingProfileTests(unittest.TestCase):
    def _explain(self, text):
        from screenshot.ingest import parse_record

        record = parse_record({"text": text}, enforce_minimum=False)
        return explain(record, enforce_minimum=False)

    def test_every_scan_profiles_writing_patterns(self):
        result = self._explain(
            "I saw him leave the building. She told me he was angry. "
            "Mistakes were made somewhere along the way that evening."
        )
        profile = result["writing_profile"]
        self.assertIn("not the person", profile["note"])
        self.assertTrue(profile["strengths"])
        self.assertTrue(profile["weaknesses"])
        self.assertIn("Writing-pattern profile", render_text(result))

    def test_directive_genre_not_assessed_not_scored(self):
        result = self._explain(
            "- Revoke access immediately\n- Rotate credentials quarterly\n"
            "- Document all exceptions\n- Notify the security team"
        )
        profile = result["writing_profile"]
        self.assertEqual(profile["genre_family"], "directive")
        self.assertTrue(profile["not_assessed"])
