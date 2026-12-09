"""Plain-language explainer for an ingested screenshot analysis.

Takes the output of ``screenshot.ingest`` (a screenshot record plus
annotations of its supplied transcription) and explains it for a
non-technical reader, in seven sections:

1. Original statement — what was actually written.
2. Action structure — who reportedly did what.
3. Information source — firsthand, hearsay, inference, unknown.
4. Evidence — what independently supports or disputes a claim.
5. Narrative changes — what changed between accounts.
6. Uncertainty — what cannot responsibly be concluded.
7. Next steps — what information or human support is needed.

The seven sections are the public output. Underneath them sits the
organizing principle — "Help people understand what was said, what
is known, what is inferred, and what remains unknown" — which the
sections map onto: the original statement is what was said; action
structure, information source, and evidence are what is known;
narrative changes are known differences between accounts, with any
reading of *why* they changed kept in the inferred bucket; uncertainty
is what remains unknown; next steps are what would turn an unknown
into a known.

Hard guardrail, stated in every output: this tool must never produce
a credibility score, a lie / danger / mental-illness / trustworthiness
classification, or anything that functions as one under another name.
A person with fragmented writing might be telling the truth. A
polished person might be fabricating. Someone experiencing suicidal
thoughts needs human support, not a linguistic classification. The
tool improves the quality of human judgment; it does not replace it.

The public surface shows only these seven sections. The technical
stylometry underneath — the annotator's full feature set, computed
measurements like type-token ratio — is for researchers and forensic
linguists, not for ordinary users. The public does not need to see a
40-feature linguistic profile; it needs to know what is established,
what is reported, and what is still uncertain.

This explainer is rule-based and template-driven — standard library
only, no language model. It can only restate what the annotator
found and what the record says; it cannot add new knowledge. A
model-backed explainer would be a different component, and would
need its own honesty checks — chiefly, that it never upgrades an
inference to a known — before it could be trusted with these
sections.

``compare(first, second)`` explains narrative changes between two
ingested records of the same event (for example a first account and
a retelling): it aligns segments in order and reports observed
differences in source attribution, modality, and verbs. Differences
are reported as differences, not as evidence of deception.

Run from the repo root:

    python3 -m screenshot.explain --input ingested.json
    python3 -m screenshot.explain --input first.json --compare second.json
"""

import argparse
import json
from pathlib import Path

PRINCIPLE = (
    "Help people understand what was said, what is known, "
    "what is inferred, and what remains unknown."
)

LIMITS = (
    "Limits: this explanation does not decide what is true, does not "
    "diagnose anyone, and does not assign credibility. Items marked "
    "'inferred' are readings of the wording, not findings about the "
    "person who wrote it. Unknowns stay unknown until new evidence arrives."
)

GUARDRAIL = (
    "What this will never do: it will never produce a credibility "
    "score, or classify someone as lying, dangerous, mentally ill, or "
    "trustworthy — or anything that functions as one of those under "
    "another name. Fragmented writing can be truthful and polished "
    "writing can be fabricating. Someone in crisis needs human support, "
    "not a linguistic classification. This tool improves the quality of "
    "human judgment; it does not replace it."
)


def _values(segment: dict, category: str) -> list[str]:
    return sorted(
        {
            ann["value"]
            for ann in segment.get("annotations", [])
            if ann.get("category") == category
        }
    )


def _tier_value(ingested: dict) -> int:
    """The best-evidence tier as an int, or a readable error.

    The CLI reads arbitrary JSON files, so a hand-built or older
    ingested file with a missing, null, or string tier must fail with
    a readable message, not a bare TypeError from a comparison.
    """
    tier = ingested.get("best_evidence", {}).get("tier")
    if isinstance(tier, bool) or not isinstance(tier, int):
        raise ValueError(
            "best_evidence tier must be an integer 0-3; "
            f"got {tier!r} — re-ingest the record to produce a valid file"
        )
    if tier not in (0, 1, 2, 3):
        raise ValueError(f"best_evidence tier must be 0-3; got {tier}")
    return tier


def _plain_verbs(values: list[str]) -> str:
    """Render raw "category:word" annotator codes in plain words.

    "perception:saw" becomes "a perception verb, 'saw'"; the codes
    themselves are researcher-facing, not public-facing language.
    """
    rendered = []
    for value in values:
        if ":" in value:
            category, word = value.split(":", 1)
            rendered.append(f"a {category.replace('_', ' ')} verb, '{word}'")
        else:
            rendered.append(value)
    if len(rendered) == 1:
        return rendered[0]
    return ", ".join(rendered[:-1]) + f" and {rendered[-1]}"


_MODALITY_WORDS = {
    "certain": "written with certainty markers",
    "possible": "written as possible, not certain",
    "intended": "written as intended action",
    "hypothetical": "written as hypothetical",
}


def _original_statement(ingested: dict) -> list[str]:
    return [segment.get("text", "") for segment in ingested.get("segments", [])]


def _action_structure(ingested: dict) -> list[str]:
    lines = []
    for segment in ingested.get("segments", []):
        verbs = _values(segment, "verb_semantics")
        # "unspecified" is an annotator code for "no role found" — it
        # is not a plain-language observation, so it is dropped here.
        agency = [a for a in _values(segment, "agency") if a != "unspecified"]
        modality = _values(segment, "modality")
        detail = f"In {segment.get('text', '')!r}: "
        parts = []
        if verbs:
            parts.append("the action verbs used are " + _plain_verbs(verbs))
        if agency:
            parts.append("the agency roles observed are " + ", ".join(agency))
        if modality:
            parts.append(
                "it is " + "; ".join(_MODALITY_WORDS.get(m, m) for m in modality)
            )
        if parts:
            lines.append(detail + "; ".join(parts) + ".")
        else:
            lines.append(detail + "no action verb or agency pattern was observed.")
    lines.append(
        "Inferred, not established: these readings describe how the "
        "account is constructed, not established facts about the writer."
    )
    return lines


def _information_source(ingested: dict) -> list[str]:
    lines = []
    for segment in ingested.get("segments", []):
        # "unknown" is an annotator code for "no source claim found" —
        # it is not a plain-language observation.
        claims = [c for c in _values(segment, "source_attribution") if c != "unknown"]
        if claims:
            lines.append(
                f"In {segment.get('text', '')!r}: the information is "
                f"presented as {', '.join(claims)}."
            )
        else:
            lines.append(
                f"In {segment.get('text', '')!r}: no source claim was observed."
            )
    lines.append(
        "Inferred, not established: these are readings of how the "
        "information is presented, not proof of where it came from."
    )
    return lines


def _evidence(ingested: dict) -> list[str]:
    tier = ingested.get("best_evidence", {})
    lines = [
        f"Best-evidence tier {tier.get('tier')} — {tier.get('tier_label')}.",
    ]
    if ingested.get("file_hash"):
        source = ingested.get("file_hash_source") or "as supplied by the caller — not checked against a file"
        lines.append(f"Image file SHA-256 {source}: {ingested['file_hash'][:16]}…")
    else:
        lines.append("No image file hash was supplied or computed.")
    lines.append(
        "The verb and source labels above are rule-based demo labels "
        "at low confidence (annotator: rule-based-demo). They describe "
        "patterns in the wording, not established facts about the writer."
    )
    lines.append(
        "Nothing in this record independently supports or disputes "
        "the claims in the text. Evidential status is 'unavailable' "
        "for every segment: a claim in the text is a claim, not a "
        "corroborated fact."
    )
    return lines


def _uncertainty(ingested: dict) -> list[str]:
    tier_value = _tier_value(ingested)
    unknown = []
    if ingested.get("image_missing"):
        unknown.append("Whether the image file exists — the supplied image_path could not be found.")
    if not ingested.get("file_hash"):
        unknown.append("Whether the screenshot file is the one described — no hash to check it against.")
    if tier_value < 3:
        unknown.append(
            "Whether the original is preserved with full context — "
            f"tier {tier_value} means the best-evidence record is incomplete."
        )
    unknown.append("Whether the transcription matches what the screenshot actually shows — no OCR was run.")
    unknown.append("Whether the screenshot is genuine and unedited — no authenticity claim is made.")
    unknown.append("Whether the claims in the text are true — this tool reads how the account is told, not whether it is true.")
    for item in ingested.get("missing", []):
        unknown.append(f"Missing from the record: {item}.")
    return unknown


def _next_steps(ingested: dict) -> list[str]:
    tier_value = _tier_value(ingested)
    steps = []
    if tier_value < 3:
        steps.append("Preserve the original file and obtain the full context of the screenshot.")
    if not ingested.get("file_hash"):
        steps.append("Obtain the image file so its hash can be recorded and checked.")
    steps.append("Check the transcription against the screenshot — it was supplied by the caller, not read by this tool.")
    steps.append("Ask the person who wrote it what they meant, rather than assuming from the wording alone.")
    steps.append(
        "If someone is in distress, offer human support — a person, not a "
        "linguistic reading. Do not treat this explanation as a judgment "
        "about them. In the US, call or text 988 (Suicide and Crisis "
        "Lifeline); if there is immediate danger, call 911. See "
        "docs/harm-communication.md §5 for the support-first response."
    )
    return steps


def explain(ingested: dict) -> dict:
    """Explain one ingested screenshot record in the seven sections."""
    if not isinstance(ingested, dict):
        raise ValueError("ingested record must be a dict")
    return {
        "screenshot_id": ingested.get("screenshot_id"),
        "principle": PRINCIPLE,
        "original_statement": _original_statement(ingested),
        "action_structure": _action_structure(ingested),
        "information_source": _information_source(ingested),
        "evidence": _evidence(ingested),
        "narrative_changes": [
            (
                "Only one account was supplied, so no changes between "
                "accounts can be shown. Supply a second account to compare."
            )
        ],
        "uncertainty": _uncertainty(ingested),
        "next_steps": _next_steps(ingested),
        "limits": LIMITS,
        "guardrail": GUARDRAIL,
    }


def compare(first: dict, second: dict) -> dict:
    """Explain narrative changes between two ingested records.

    Segments are aligned in order. Reported differences are observed
    differences in source attribution, modality, and verbs — never
    evidence of deception, and never a credibility judgment.
    """
    if not isinstance(first, dict) or not isinstance(second, dict):
        raise ValueError("both records must be dicts")
    first_segments = first.get("segments", [])
    second_segments = second.get("segments", [])
    changes = []
    first_event = first.get("event_id")
    second_event = second.get("event_id")
    if first_event and second_event and first_event != second_event:
        changes.append(
            f"Warning: these records name different events "
            f"({first_event!r} vs {second_event!r}), so the 'changes' "
            "below may be meaningless — only compare accounts of the "
            "same event."
        )
    if len(first_segments) != len(second_segments):
        changes.append(
            f"The first account has {len(first_segments)} segment(s); "
            f"the second has {len(second_segments)}. Segments are "
            "compared in order below; the unmatched ones are listed "
            "afterwards, because added and omitted details are exactly "
            "what changed."
        )
    for index, (a, b) in enumerate(zip(first_segments, second_segments), start=1):
        a_source = _values(a, "source_attribution")
        b_source = _values(b, "source_attribution")
        a_modality = _values(a, "modality")
        b_modality = _values(b, "modality")
        a_verbs = _values(a, "verb_semantics")
        b_verbs = _values(b, "verb_semantics")
        if a_source != b_source:
            changes.append(
                f"Segment {index}: the source claim changed from "
                f"{', '.join(a_source) or 'none observed'} to "
                f"{', '.join(b_source) or 'none observed'} — "
                f"{a.get('text', '')!r} became {b.get('text', '')!r}. "
                "This is an observed difference in how the information "
                "is presented, not evidence that either version is true "
                "or false."
            )
        if a_modality != b_modality:
            changes.append(
                f"Segment {index}: the modality changed from "
                f"{', '.join(a_modality) or 'none observed'} to "
                f"{', '.join(b_modality) or 'none observed'}."
            )
        if a_verbs != b_verbs:
            changes.append(
                f"Segment {index}: the action verbs changed from "
                f"{_plain_verbs(a_verbs) if a_verbs else 'none observed'} to "
                f"{_plain_verbs(b_verbs) if b_verbs else 'none observed'}."
            )
        if a_source == b_source and a_modality == b_modality and a_verbs == b_verbs:
            changes.append(
                f"Segment {index}: no change in source claim, modality, "
                "or action verbs was observed."
            )
    # Unmatched segments are shown, not dropped: an added or omitted
    # detail is itself a narrative change, and it is the core signal
    # for tracking how a rumor changed as it spread.
    if len(first_segments) > len(second_segments):
        for segment in first_segments[len(second_segments):]:
            changes.append(
                "Present in the first account but not the second: "
                f"{segment.get('text', '')!r}. This is an observed "
                "difference, not evidence that either version is true "
                "or false."
            )
    elif len(second_segments) > len(first_segments):
        for segment in second_segments[len(first_segments):]:
            changes.append(
                "Added in the second account: "
                f"{segment.get('text', '')!r}. This is an observed "
                "difference, not evidence that either version is true "
                "or false."
            )
    return {
        "first_id": first.get("screenshot_id"),
        "second_id": second.get("screenshot_id"),
        "principle": PRINCIPLE,
        "narrative_changes": changes,
        "limits": LIMITS,
        "guardrail": GUARDRAIL,
    }


SECTIONS = (
    ("Original statement", "original_statement"),
    ("Action structure", "action_structure"),
    ("Information source", "information_source"),
    ("Evidence", "evidence"),
    ("Narrative changes", "narrative_changes"),
    ("Uncertainty", "uncertainty"),
    ("Next steps", "next_steps"),
)


def render_text(explanation: dict) -> str:
    """Render an explanation as plain text for a non-technical reader."""
    screenshot_id = explanation.get("screenshot_id") or "(no id supplied)"
    lines = [f"Screenshot {screenshot_id}", ""]
    for heading, key in SECTIONS:
        lines.append(f"{heading}:")
        items = explanation.get(key, [])
        if items:
            for item in items:
                lines.append(f"  - {item}")
        else:
            lines.append("  - Nothing to show here.")
        lines.append("")
    lines.append(explanation.get("limits", LIMITS))
    lines.append("")
    lines.append(explanation.get("guardrail", GUARDRAIL))
    return "\n".join(lines) + "\n"


def render_comparison_text(comparison: dict) -> str:
    """Render a two-record comparison as plain text."""
    lines = [
        f"Narrative changes: {comparison.get('first_id') or '(no id supplied)'} → {comparison.get('second_id') or '(no id supplied)'}",
        "",
        "Narrative changes:",
    ]
    items = comparison.get("narrative_changes", [])
    if items:
        for item in items:
            lines.append(f"  - {item}")
    else:
        lines.append("  - Nothing to show here.")
    lines.append("")
    lines.append(comparison.get("limits", LIMITS))
    lines.append("")
    lines.append(comparison.get("guardrail", GUARDRAIL))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Ingested record JSON file (from screenshot.ingest)")
    parser.add_argument("--compare", help="Second ingested record JSON file to compare against --input")
    args = parser.parse_args()
    first = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if args.compare:
        second = json.loads(Path(args.compare).read_text(encoding="utf-8"))
        print(render_comparison_text(compare(first, second)), end="")
    else:
        print(render_text(explain(first)), end="")


if __name__ == "__main__":
    main()
