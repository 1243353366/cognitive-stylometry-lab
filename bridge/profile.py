"""Complementary Python bridge for the stacked profile.

This mirrors the JavaScript demo in ``script.js`` and the rules in
``docs/stacked-profile.md``, in a second language. It is complementary,
not a replacement: the same layers, the same profile-formation rules,
and the same guard — no diagnosis, no verdict.

The LAYERS text below is verbatim from ``docs/stacked-profile.md`` —
same seven layers, same wording — so the claim "one stack, two
languages" holds in detail, not just in outline. ``script.js``
``PROFILE_LAYERS`` carries the same verbatim text.

Stdlib only. No analysis runs here: observations are supplied by the
caller, with exact evidence, and the profile only summarises what
those observations support. Run the illustrative demo with::

    python3 -m bridge.profile demo

Run the tests with::

    python3 -m unittest discover -s bridge -v
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field

# Verbatim from docs/stacked-profile.md. Keep all three in sync.
LAYERS = [
    {
        "id": "conflict",
        "name": "Conflict spectrum",
        "contributes": "Conflict behavior: initiation, engagement, motivation, regulation, responsibility, termination",
        "cannot_establish": "A fixed personality type",
    },
    {
        "id": "observing",
        "name": "Observing vs. inferring",
        "contributes": "Inference limits: observable behavior (high confidence) vs. tendencies (low–moderate) vs. diagnosis (very low from writing alone)",
        "cannot_establish": "Intentions, private emotions, attachment, diagnosis, whether someone is consciously manipulating someone",
    },
    {
        "id": "attribution",
        "name": "Behavioral attribution",
        "contributes": "Authorship resemblance, thinking style, emotional/interpersonal signatures, cross-domain attribution (83.5% in-domain vs. 34.3% cross-domain)",
        "cannot_establish": "Identity from similarity alone",
    },
    {
        "id": "translation",
        "name": "Post-translation authorship",
        "contributes": "What survives translation: conceptual framing, argument structure, information structure; what translation destroys; anonymization limits",
        "cannot_establish": "That translation makes a text unattributable",
    },
    {
        "id": "forensic",
        "name": "Forensic behavioral analysis",
        "contributes": "Proposed: discourse patterns, pragmatic fingerprinting, provenance, cross-platform consistency, collaborative authorship, temporal drift, calibration, confounds",
        "cannot_establish": "Anything, until implemented and validated — it is a proposal",
    },
    {
        "id": "ai",
        "name": "AI detection vs. AI stylometry",
        "contributes": "Which model produced a passage (Q1) and what AI contributed regardless of model (Q2); Pangram baseline; feature extraction",
        "cannot_establish": "A single percentage as a profile",
    },
    {
        "id": "ealf",
        "name": "Emotional forensics (EALF)",
        "contributes": "Observable emotional expression and change from baseline; possible activation with alternatives and confidence. Includes the neuropsychological and personality-pattern comparison layer (NPD, BPD, autism, ADHD) as a sub-layer of EALF, not a separate layer",
        "cannot_establish": "Actual emotional state, trauma history, or psychological condition; a diagnosis of any condition",
    },
]

LAYER_IDS = {layer["id"] for layer in LAYERS}

# EALF dimensions. Verbatim from docs/emotional-forensics.md. These are
# hypotheses to test, not diagnostic signatures. Enforced for EALF
# observations below — this list is not decorative.
EALF_DIMENSIONS = [
    "stress",
    "anger",
    "fear",
    "trauma-related expression",
    "moral outrage",
    "shame",
    "grief",
]

# Phases for baseline / threat / recovery (stacked-profile rule 2).
PHASES = ("baseline", "threat", "recovery")

# Confidence is qualitative and capped. "uncertain" is not a higher
# grade than "possible" — it is the outcome when layers conflict.
CONFIDENCES = ("low", "possible", "uncertain")

# Stance: what an observation says about its dimension. Conflict is
# defined by stance, not by phase — baseline vs. threat is change,
# not disagreement; "supports" vs. "opposes" is disagreement.
STANCES = ("supports", "opposes", "unclear")


@dataclass
class Observation:
    """One recorded observation, in one layer.

    ``evidence`` is the exact linguistic evidence (a quote, not a
    paraphrase). ``alternatives`` are the competing explanations
    considered. ``phase`` is baseline / threat / recovery. ``stance``
    is whether the observation supports, opposes, or is unclear about
    its dimension. ``frequency`` is recorded only — it never raises
    confidence on its own.
    """

    layer: str
    dimension: str
    evidence: str
    context: str = ""
    frequency: int = 1
    alternatives: list[str] = field(default_factory=list)
    confidence: str = "low"
    phase: str = "baseline"
    stance: str = "supports"

    def __post_init__(self) -> None:
        if self.layer not in LAYER_IDS:
            raise ValueError(f"unknown layer: {self.layer!r}")
        if not self.evidence.strip():
            raise ValueError("observation requires exact evidence, not an empty string")
        if self.confidence not in CONFIDENCES:
            raise ValueError(f"unknown confidence: {self.confidence!r}")
        if self.phase not in PHASES:
            raise ValueError(f"unknown phase: {self.phase!r}")
        if self.stance not in STANCES:
            raise ValueError(f"unknown stance: {self.stance!r}")
        if self.frequency < 1:
            raise ValueError("frequency must be at least 1")
        if self.layer == "ealf" and self.dimension not in EALF_DIMENSIONS:
            raise ValueError(
                f"EALF dimension must be one of {EALF_DIMENSIONS}, not {self.dimension!r}"
            )


@dataclass
class StackedProfile:
    """A stacked profile: observations grouped by dimension.

    A dimension is only ever summarised, never diagnosed. The profile
    has no diagnosis field and no verdict field by design.
    """

    observations: list[Observation] = field(default_factory=list)

    def add(self, observation: Observation) -> None:
        self.observations.append(observation)

    def supporting_layers(self, dimension: str) -> list[str]:
        """Independent layers supporting a dimension, in stack order.

        Only observations with stance "supports" count as supporting.
        An "opposes" observation is disagreement, not support, and an
        "unclear" observation is neither — neither counts toward the
        convergence that raises a dimension to "possible"."""
        seen = {
            obs.layer
            for obs in self.observations
            if obs.dimension == dimension and obs.stance == "supports"
        }
        return [layer["id"] for layer in LAYERS if layer["id"] in seen]

    def has_conflict(self, dimension: str) -> bool:
        """True when observations in a dimension genuinely disagree:
        at least one supports it and at least one opposes it. A change
        of phase (baseline vs. threat) on its own is not a conflict —
        that is change from baseline, which EALF expects."""
        stances = {
            obs.stance for obs in self.observations if obs.dimension == dimension
        }
        return "supports" in stances and "opposes" in stances

    def dimension_summary(self, dimension: str) -> dict:
        layers = self.supporting_layers(dimension)
        obs = [o for o in self.observations if o.dimension == dimension]
        if self.has_conflict(dimension):
            confidence = "uncertain"
        elif any(o.confidence == "uncertain" for o in obs):
            # An uncertain observation surfaces as uncertainty, never
            # silently downgraded to "low".
            confidence = "uncertain"
        elif len(layers) >= 2 and all(o.confidence == "possible" for o in obs):
            # Convergence raises confidence only when the observations
            # themselves are each "possible". Two "low" observations do
            # not add up to "possible" — frequency and layer count never
            # raise confidence on their own.
            confidence = "possible"
        else:
            confidence = "low"
        return {
            "dimension": dimension,
            "supporting_layers": layers,
            "confidence": confidence,
            "observation_count": len(obs),
            "diagnosis": None,
            "verdict": None,
        }

    def summary(self) -> dict:
        dimensions = sorted({obs.dimension for obs in self.observations})
        return {
            "layers": [layer["id"] for layer in LAYERS],
            "dimensions": [self.dimension_summary(d) for d in dimensions],
            "diagnosis": None,
            "verdict": None,
        }


def demo_profile() -> StackedProfile:
    """Illustrative profile only. The first evidence is a truncation
    of the activation quote in docs/emotional-forensics.md; the
    second exchange is invented for illustration and appears nowhere
    in the docs. No real author is profiled, and the two observations
    use different evidence — the same sentence is never counted twice
    as two independent layers converging."""
    profile = StackedProfile()
    profile.add(
        Observation(
            layer="ealf",
            dimension="anger",
            evidence="I've explained this three times. Nobody is actually addressing the evidence.",
            context="within-author comparison vs. baseline: 'I disagree with the decision. The evidence doesn't support it.'",
            frequency=1,
            alternatives=["texting habits", "haste", "platform constraints"],
            confidence="possible",
            phase="threat",
        )
    )
    profile.add(
        Observation(
            layer="conflict",
            dimension="anger",
            evidence="I keep raising the evidence and the conversation moves on to something else.",
            context="a separate exchange; rhetorical questioning and interpersonal attribution",
            frequency=1,
            alternatives=["genuine request for an answer"],
            confidence="possible",
            phase="threat",
        )
    )
    return profile


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stacked-profile bridge demo (illustrative only, no diagnosis)."
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="demo",
        choices=["demo", "layers"],
        help="what to show (default: demo)",
    )
    args = parser.parse_args(argv)
    if args.command == "layers":
        print(json.dumps(LAYERS, indent=2))
    else:
        print(json.dumps(demo_profile().summary(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
