"""Tests for bridge/profile.py. Stdlib unittest only.

Run from the repo root:  python3 -m unittest discover -s bridge -v
"""

import json
import pathlib
import unittest

from bridge.profile import (
    EALF_DIMENSIONS,
    LAYERS,
    Observation,
    StackedProfile,
    demo_profile,
    main,
)


def obs(layer="ealf", dimension="anger", **kwargs):
    kwargs.setdefault("evidence", "I've explained this three times.")
    kwargs.setdefault("confidence", "possible")
    return Observation(layer=layer, dimension=dimension, **kwargs)


class TestLayers(unittest.TestCase):
    def test_seven_layers_in_stack_order(self):
        self.assertEqual(len(LAYERS), 7)
        self.assertEqual(
            [layer["id"] for layer in LAYERS],
            ["conflict", "observing", "attribution", "translation", "forensic", "ai", "ealf"],
        )

    def test_every_layer_states_what_it_cannot_establish(self):
        for layer in LAYERS:
            self.assertTrue(layer["cannot_establish"], layer["id"])

    def test_layers_match_stacked_profile_doc_verbatim(self):
        doc = (
            pathlib.Path(__file__).resolve().parent.parent
            / "docs"
            / "stacked-profile.md"
        ).read_text()
        for layer in LAYERS:
            self.assertIn(layer["contributes"], doc, layer["id"])
            self.assertIn(layer["cannot_establish"], doc, layer["id"])

    def test_layer_3_keeps_cross_domain_figures(self):
        self.assertIn("83.5%", LAYERS[2]["contributes"])
        self.assertIn("34.3%", LAYERS[2]["contributes"])

    def test_layer_4_uses_reworded_form(self):
        self.assertEqual(
            LAYERS[3]["cannot_establish"],
            "That translation makes a text unattributable",
        )

    def test_ealf_layer_names_neuropsych_sub_layer(self):
        self.assertIn("neuropsychological", LAYERS[6]["contributes"])
        self.assertIn("not a separate layer", LAYERS[6]["contributes"])


class TestObservations(unittest.TestCase):
    def test_unknown_layer_rejected(self):
        with self.assertRaises(ValueError):
            obs(layer="mind-reading")

    def test_empty_evidence_rejected(self):
        with self.assertRaises(ValueError):
            obs(evidence="  ")

    def test_unknown_confidence_rejected(self):
        with self.assertRaises(ValueError):
            obs(confidence="certain")

    def test_unknown_phase_rejected(self):
        with self.assertRaises(ValueError):
            obs(phase="forever")

    def test_unknown_stance_rejected(self):
        with self.assertRaises(ValueError):
            obs(stance="shouts")

    def test_frequency_below_one_rejected(self):
        with self.assertRaises(ValueError):
            obs(frequency=0)

    def test_ealf_dimension_must_be_a_listed_dimension(self):
        with self.assertRaises(ValueError):
            obs(dimension="frustration")
        # and the listed dimensions are accepted
        for dimension in EALF_DIMENSIONS:
            obs(dimension=dimension)


class TestStacking(unittest.TestCase):
    def test_single_layer_never_establishes_a_dimension(self):
        profile = StackedProfile()
        profile.add(obs())
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "low")

    def test_two_possible_layers_raise_it_to_possible(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf"))
        profile.add(obs(layer="conflict", evidence="I keep raising the evidence."))
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "possible")

    def test_two_low_layers_do_not_add_up_to_possible(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf", confidence="low"))
        profile.add(obs(layer="conflict", evidence="I keep raising the evidence.", confidence="low"))
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "low")

    def test_supporting_layers_returned_in_stack_order(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf"))
        profile.add(obs(layer="conflict", evidence="I keep raising the evidence."))
        self.assertEqual(
            profile.dimension_summary("anger")["supporting_layers"],
            ["conflict", "ealf"],
        )

    def test_phase_change_alone_is_not_conflict(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf", phase="baseline"))
        profile.add(obs(layer="conflict", evidence="I keep raising the evidence.", phase="threat"))
        self.assertFalse(profile.has_conflict("anger"))
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "possible")

    def test_opposing_stances_force_uncertain(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf", phase="threat"))
        profile.add(
            obs(layer="conflict", evidence="The evidence was addressed.", phase="threat", stance="opposes")
        )
        self.assertTrue(profile.has_conflict("anger"))
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "uncertain")
        # The opposing layer is disagreement, not support.
        self.assertEqual(
            profile.dimension_summary("anger")["supporting_layers"], ["ealf"]
        )

    def test_unclear_stance_does_not_count_as_support(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf"))
        profile.add(
            obs(layer="conflict", evidence="Maybe the evidence was addressed.", stance="unclear")
        )
        self.assertEqual(
            profile.dimension_summary("anger")["supporting_layers"], ["ealf"]
        )
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "low")

    def test_uncertain_observation_surfaces_as_uncertain(self):
        profile = StackedProfile()
        profile.add(obs(layer="ealf", confidence="uncertain"))
        profile.add(obs(layer="conflict", evidence="I keep raising the evidence."))
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "uncertain")

    def test_profile_has_no_diagnosis_or_verdict(self):
        profile = StackedProfile()
        profile.add(obs())
        summary = profile.summary()
        self.assertIsNone(summary["diagnosis"])
        self.assertIsNone(summary["verdict"])
        self.assertIsNone(summary["dimensions"][0]["diagnosis"])
        self.assertIsNone(summary["dimensions"][0]["verdict"])

    def test_demo_uses_two_distinct_evidences(self):
        profile = demo_profile()
        evidences = [o.evidence for o in profile.observations]
        self.assertEqual(len(evidences), 2)
        self.assertNotIn(evidences[0], evidences[1])
        self.assertNotIn(evidences[1], evidences[0])
        self.assertEqual(profile.dimension_summary("anger")["confidence"], "possible")

    def test_cli_demo_returns_zero(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main([]), 0)  # no-arg defaults to demo


if __name__ == "__main__":
    unittest.main()
