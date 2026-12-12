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

The summary and the seven sections are the public output. Underneath them sits the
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

The public surface shows only the summary and these seven sections. The technical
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

After ingestion, ``explain`` also sums the whole record up in a
plain-language summary sorted by the same principle — what was said,
what is known, what is inferred, what remains unknown — presented
alongside the seven sections, not replacing them. The summary is
rule-based and template-driven like the rest of this module: it
restates the record and the annotator's labels and adds no new
knowledge. It is not a language model and must not be called AI.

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
import itertools
import json
from pathlib import Path

from corpus.scripts.document_genre import GENRE_FAMILIES, classify_genre
from screenshot.ingest import (
    MIN_SAMPLE_WORDS,
    SAMPLE_TOO_SHORT_MESSAGE,
    count_words,
)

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
    annotations = segment.get("annotations", [])
    if not isinstance(annotations, list):
        return []
    return sorted(
        {
            ann["value"]
            for ann in annotations
            if isinstance(ann, dict)
            and ann.get("category") == category
            and isinstance(ann.get("value"), str)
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



BOTH_SIDES_NOTE = (
    "Both sides, not a verdict: each observed pattern below can be "
    "produced by more than one cause. The competing explanations are "
    "listed without ranking, ordinary causes first. Probability "
    "appears only as calibrated pattern attribution, and only for "
    "source labels: calibration pass 2 on synthetic samples scored "
    "source attribution accuracy 0.650 (majority-class baseline "
    "0.400; claimed-class-only 0.417; every miss fell to 'unknown'; "
    "zero false claims) — an aggregate synthetic accuracy, not the "
    "probability that any label here is right. The other patterns "
    "below are uncalibrated observations. There is no probability "
    "here "
    "about deception, and none about trauma or any "
    "diagnosis. This is not a diagnosis."
)

# Competing explanations per observed pattern. Each entry:
# (pattern, trauma-consistent, strategic-consistent, ordinary,
#  discriminating context). Wording is fixed template text: it
# describes what each cause can produce in general, never what
# produced this text.
_BOTH_SIDES = {
    "source_uncertainty": (
        "Segments whose information source could not be classified",
        "Trauma-consistent: source-monitoring difficulty and fragmented recall can leave the origin of a detail unstated or blurred.",
        "Strategic-consistent: leaving the source unstated can also avoid committing to a checkable origin.",
        "Ordinary causes: the writer may assume the source is obvious, be writing quickly, or be summarising.",
        "What would discriminate: asking how the writer knows each detail, and whether independent records exist.",
    ),
    "hearsay": (
        "Hearsay-claimed segments",
        "Trauma-consistent: repeating what others said can fill gaps where direct recall is fragmented or avoided.",
        "Strategic-consistent: attributing a claim to others can also spread it while keeping distance from it.",
        "Ordinary causes: relaying secondhand information is normal communication, especially in group settings.",
        "What would discriminate: naming the original source and checking whether they said it.",
    ),
    "inference": (
        "Inference-marked segments",
        "Trauma-consistent: threat-focused interpretation can present conclusions about intent or danger as readings of the situation.",
        "Strategic-consistent: presenting an inference can also steer a reader toward a conclusion without stating it as fact.",
        "Ordinary causes: people routinely infer motives and fill gaps; marking it as inference is ordinary honesty about limits.",
        "What would discriminate: separating what was observed from what was concluded, and testing the conclusion against records.",
    ),
    "agency_blur": (
        "Segments with blurred or unclear agency",
        "Trauma-consistent: passive or agentless constructions and pronoun shifts appear in some trauma narratives in small exploratory studies.",
        "Strategic-consistent: omitting who acted can also reduce accountability for an action.",
        "Ordinary causes: passive voice is a normal stylistic choice, common in formal, translated, or hurried writing.",
        "What would discriminate: asking who did what, in order, and comparing with the writer's baseline style.",
    ),
    "certainty": (
        "Certainty markers",
        "Trauma-consistent: certainty can rise as an account is retold, including where peripheral details shift over time.",
        "Strategic-consistent: emphatic certainty can also be used to close down questioning.",
        "Ordinary causes: certainty markers are ordinary emphasis and vary by personality, culture, and medium.",
        "What would discriminate: whether certainty tracks checkable detail or grows as detail thins across retellings.",
    ),
    "possibility": (
        "Possibility markers",
        "Trauma-consistent: hedging can reflect genuine uncertainty about sequence or detail after a distressing event.",
        "Strategic-consistent: hedging can also keep a claim deniable.",
        "Ordinary causes: hedging is normal politeness and accuracy about uncertain memory.",
        "What would discriminate: whether hedges cluster on checkable claims or spread evenly.",
    ),
    "fragmentation": (
        "Short, fragmented segments",
        "Trauma-consistent: fragmented, disorganised narration is described in exploratory trauma-linguistics work.",
        "Strategic-consistent: fragmentation can also withhold connective detail that would make an account checkable.",
        "Ordinary causes: exhaustion, stress, a phone keyboard, time pressure, or a second language all fragment writing.",
        "What would discriminate: the writer's baseline writing under calm conditions, and the medium and conditions of writing.",
    ),
    "repetition": (
        "Repeated words or phrases",
        "Trauma-consistent: linguistic repetition is described in exploratory trauma-linguistics work.",
        "Strategic-consistent: repetition can also emphasise a chosen point or pad an account.",
        "Ordinary causes: repetition is ordinary emphasis, and common in speech transcribed as text.",
        "What would discriminate: whether repetition centres on the event or on a persuasive claim, against baseline style.",
    ),
    "directive": (
        "Segments stated as directives (imperative, actor omitted by convention)",
        "Not applicable here: an omitted actor in an imperative is a grammatical convention of policy and procedural writing, not a narrative feature, so this pattern is not read as trauma-consistent.",
        "Not applicable here: the same convention means it is not read as evidence of strategic distancing either.",
        "Ordinary cause: directives name the action and leave the actor implicit — 'rotate credentials' addresses whoever is running the procedure. The omission is the form working as intended.",
        "What would discriminate: whether the surrounding text names the actor where it matters. If the document is directive throughout, actor omission carries no signal at all.",
    ),
    "heading": (
        "Heading lines (structure, not sentences)",
        "Not applicable here: a heading carries no agency or source claim to read.",
        "Not applicable here: the same applies.",
        "Ordinary cause: a heading labels the section under it. It is not a sentence, so an omitted actor in it means nothing.",
        "What would discriminate: whether the section under the heading makes claims, and how it supports them.",
    ),
}


ANALYST_FRAME = (
    "Analyst frame — both sides includes the side doing the "
    "analysing: what is your relationship to this account, what "
    "outcome do you want, and what would your own writing look "
    "like under the same conditions? Your position, baseline, and "
    "stake are part of the context that discriminates these "
    "explanations. The pattern is not the person, including when "
    "the person is you."
)

def _both_sides(ingested: dict) -> dict:
    segments = [
        s for s in ingested.get("segments", []) if isinstance(s, dict)
    ]
    counts = {key: 0 for key in _BOTH_SIDES}
    # Two of these counters used to count silence: an omitted actor in
    # a policy bullet was scored as blurred agency, and a directive was
    # scored as a segment that failed to state a source. Both are the
    # convention of the form, not a feature of the account, so they are
    # gated on genre here and reported as their own pattern instead.
    source_applies = _gate(ingested, "source_provenance")
    agency_applies = _gate(ingested, "agency_omission")
    for segment in segments:
        directive = _is_directive(segment)
        heading = _is_heading(segment) and not directive
        sources = _values(segment, "source_attribution")
        if directive:
            counts["directive"] += 1
        elif heading:
            counts["heading"] += 1
        elif source_applies and (not sources or sources == ["unknown"]):
            counts["source_uncertainty"] += 1
        if "hearsay claimed" in sources:
            counts["hearsay"] += 1
        if "inference" in sources:
            counts["inference"] += 1
        agency = _values(segment, "agency")
        if not directive and not heading and agency_applies and (
            not agency or agency == ["unspecified"]
        ):
            counts["agency_blur"] += 1
        modality = _values(segment, "modality")
        if "certain" in modality:
            counts["certainty"] += 1
        if "possible" in modality:
            counts["possibility"] += 1
        words = str(segment.get("text", "")).split()
        # A four-word bullet is the form, not fragmentation: "Do not
        # delete logs." is complete. Only prose segments are counted.
        if 0 < len(words) <= 5 and not directive and not heading:
            counts["fragmentation"] += 1
        lowered = [w.strip(".,!?;:\"'").lower() for w in words]
        content = [w for w in lowered if len(w) >= 4]
        bigrams = list(itertools.pairwise(lowered))
        if len(words) >= 6 and (
            len(content) != len(set(content))
            or len(bigrams) != len(set(bigrams))
        ):
            counts["repetition"] += 1
    patterns = []
    for key, (title, trauma, strategic, ordinary, discriminate) in (
        _BOTH_SIDES.items()
    ):
        if counts[key]:
            patterns.append(
                {
                    "pattern": title,
                    "observed_segments": counts[key],
                    "explanations": [ordinary, trauma, strategic],
                    "discriminating_context": discriminate,
                }
            )
    return {
        "note": BOTH_SIDES_NOTE,
        "analyst_frame": ANALYST_FRAME,
        "total_segments": len(segments),
        "patterns": patterns,
    }


PROFILE_NOTE = (
    "Writing-pattern profile: strengths and weaknesses of this "
    "sample as writing, stacked across the observed patterns. It "
    "profiles the text supplied, not the person who supplied it: "
    "no diagnosis, no credibility score, and no probability "
    "about deception, trauma, or any condition, and inferred patterns are never "
    "upgraded to known. Genre limits apply: where the genre "
    "suppresses a reading, that layer is listed as not assessed "
    "rather than scored."
)


_PRONOUN_CLASSES = (
    "first_person_singular", "first_person_plural", "second_person",
    "third_person", "impersonal",
)
_VERB_CATEGORIES = (
    "physical_action", "communication", "mental_state", "causation",
    "movement", "intentionality", "perception", "epistemic",
)
_ABSTRACTION_LEVELS = ("descriptive_action", "interpretive_action", "state")


def _annotation_counts(segment: dict, category: str) -> dict:
    """Occurrence counts by value prefix; _values() deduplicates."""
    counts: dict = {}
    annotations = segment.get("annotations", [])
    if not isinstance(annotations, list):
        return counts
    for ann in annotations:
        if (
            isinstance(ann, dict)
            and ann.get("category") == category
            and isinstance(ann.get("value"), str)
            and ":" in ann["value"]
        ):
            prefix = ann["value"].split(":", 1)[0]
            counts[prefix] = counts.get(prefix, 0) + 1
    return counts


def _stylometry_layer(prose: list, directive_family: bool) -> dict:
    """Action verbs + pronoun distancing, observed/inferred/unknown.

    Counts are textual positioning only. Pronoun distribution is
    never converted into a deception, trauma, diagnosis, or
    credibility reading: genre convention, fictional framing,
    emotion regulation, audience, and ordinary focus on other
    people produce the same distributions. Directive genre is
    not assessed: omitted actors and second-person address are
    the convention of the form.
    """
    if directive_family:
        return {
            "status": "not_assessed",
            "genre_gate": "suppressed_directive",
            "observed": None,
            "inferred": [],
            "unknown": [
                "Pronoun and action-verb distribution: not assessed "
                "— directive genre, where omitted actors are the "
                "convention of the form.",
            ],
        }
    pronouns = {name: 0 for name in _PRONOUN_CLASSES}
    verbs = {name: 0 for name in _VERB_CATEGORIES}
    abstraction = {name: 0 for name in _ABSTRACTION_LEVELS}
    displaced = 0
    experiencer = 0
    for segment in prose:
        seg_pronouns = _annotation_counts(segment, "pronoun_reference")
        for name in pronouns:
            pronouns[name] += seg_pronouns.get(name, 0)
        seg_verbs = _annotation_counts(segment, "verb_semantics")
        for name in verbs:
            verbs[name] += seg_verbs.get(name, 0)
        seg_abs = _annotation_counts(segment, "verb_abstraction")
        for name in abstraction:
            abstraction[name] += seg_abs.get(name, 0)
        action = (
            seg_abs.get("descriptive_action", 0)
            + seg_abs.get("interpretive_action", 0)
        )
        first_person = (
            seg_pronouns.get("first_person_singular", 0)
            + seg_pronouns.get("first_person_plural", 0)
        )
        if seg_pronouns.get("third_person", 0) and action and not first_person:
            displaced += 1
        if "experiencer" in _values(segment, "agency"):
            experiencer += 1
    total_pronouns = sum(pronouns.values())

    def share(name):
        if not total_pronouns:
            return None
        # Integer half-even rounding so Python and JS agree exactly
        # on tie cases (float round() acts on binary representation).
        numerator = pronouns[name] * 10000
        quotient, remainder = divmod(numerator, total_pronouns)
        if 2 * remainder > total_pronouns or (
            2 * remainder == total_pronouns and quotient % 2 == 1
        ):
            quotient += 1
        return quotient / 10000

    return {
        "status": "assessed",
        "genre_gate": "applied",
        "observed": {
            "prose_segments": len(prose),
            "pronoun_counts": pronouns,
            "pronoun_total": total_pronouns,
            "first_person_singular_share_of_pronouns": share(
                "first_person_singular"
            ),
            "third_person_share_of_pronouns": share("third_person"),
            "action_verb_counts": verbs,
            "verb_abstraction_counts": abstraction,
            "third_person_action_segments": displaced,
            "first_person_experiencer_segments": experiencer,
        },
        "inferred": [
            "Pronoun distribution and verb abstraction describe how "
            "the text positions actors and actions. Competing "
            "explanations, ordinary first: genre convention and "
            "audience; fictional or mythic framing, where action is "
            "displaced into character (see "
            "docs/fiction-myth-medium.md); emotion regulation, "
            "where reduced first-person language is associated in "
            "experiments with successful regulation; ordinary focus "
            "on other people; and only among others, distancing "
            "from the account. No explanation is selected.",
        ],
        "unknown": [
            "Whether any distribution reflects deception, trauma, "
            "diagnosis, sincerity, or credibility: unknown, and not "
            "estimated. Within-person comparison under comparable "
            "genre and audience would be needed before a shift "
            "means anything at all.",
        ],
    }


def _writing_profile(ingested: dict) -> dict:
    """Stacked strengths/weaknesses of the writing patterns.

    Every scan produces this. Strengths are observed pattern
    presences that help a reader (source marking, agency named,
    calibrated modality); weaknesses are observed absences or
    blurs. Both sides still apply to every entry via both_sides;
    this block only stacks what was observed.
    """
    segments = [
        s for s in ingested.get("segments", []) if isinstance(s, dict)
    ]
    genre = _genre_of(ingested)
    source_applies = _gate(ingested, "source_provenance")
    agency_applies = _gate(ingested, "agency_omission")
    prose = [
        s for s in segments
        if not _is_directive(s) and not _is_heading(s)
    ]
    strengths, weaknesses, not_assessed = [], [], []
    if source_applies and prose:
        marked = sum(
            1 for s in prose
            if _values(s, "source_attribution")
            and _values(s, "source_attribution") != ["unknown"]
        )
        if marked:
            strengths.append(
                f"Source marking present in {marked} of {len(prose)} "
                "prose segments: how information was obtained is "
                "stated, which lets a reader weigh it."
            )
        unmarked = len(prose) - marked
        if unmarked:
            weaknesses.append(
                f"Source unmarked in {unmarked} of {len(prose)} prose "
                "segments: firsthand, hearsay, and inference cannot "
                "be separated there."
            )
    elif not source_applies:
        not_assessed.append(
            "Source marking: not assessed — directive genre, where "
            "source claims are not the form's job."
        )
    if agency_applies and prose:
        named = sum(
            1 for s in prose if "actor" in _values(s, "agency")
        )
        if named:
            strengths.append(
                f"Agency named in {named} of {len(prose)} prose "
                "segments: who acted is stated."
            )
        blurred = len(prose) - named
        if blurred:
            weaknesses.append(
                f"Agency blurred or absent in {blurred} of "
                f"{len(prose)} prose segments: who did what is "
                "unclear there. Ordinary, trauma-consistent, and "
                "strategic-consistent explanations all remain open; "
                "see both sides."
            )
    elif not agency_applies:
        not_assessed.append(
            "Agency omission: not assessed — directive genre, where "
            "the omitted actor is the convention of the form."
        )
    directive_family = GENRE_FAMILIES.get(str(genre.get("primary"))) == "directive"
    hedged = sum(
        1 for s in prose if "possible" in _values(s, "modality")
    )
    certain = sum(
        1 for s in prose if "certain" in _values(s, "modality")
    )
    if hedged:
        strengths.append(
            f"Possibility markers present in {hedged} segment(s): "
            "claims are hedged rather than stated as certain. "
            "Whether the hedge is calibrated is not assessed."
        )
    if certain and not directive_family:
        weaknesses.append(
            f"Certainty markers in {certain} segment(s): check "
            "whether certainty tracks checkable detail or outruns it."
        )
    fragmented = sum(
        1 for s in prose if 0 < len(str(s.get("text", "")).split()) <= 5
    )
    if fragmented and not directive_family:
        weaknesses.append(
            f"{fragmented} short fragmented segment(s): connective "
            "detail a reader needs may be missing. Exhaustion, "
            "medium, and second language are ordinary causes."
        )
    if not strengths:
        strengths.append(
            "No pattern strengths observed in this sample under the "
            "readings that apply to its genre."
        )
    if not weaknesses:
        weaknesses.append(
            "No pattern weaknesses observed in this sample under the "
            "readings that apply to its genre."
        )
    return {
        "note": PROFILE_NOTE,
        "genre": genre.get("primary"),
        "genre_family": GENRE_FAMILIES.get(str(genre.get("primary"))),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "not_assessed": not_assessed,
        "stylometry_layer": _stylometry_layer(prose, directive_family),
    }



def _genre_of(ingested: dict) -> dict:
    """Layer 0 for this record.

    Stored at ingestion. Older records without it are classified here
    from their segments, so nothing silently loses the layer.
    """
    genre = ingested.get("document_genre")
    if isinstance(genre, dict) and genre.get("primary"):
        return genre
    text = "\n".join(
        str(segment.get("text", ""))
        for segment in ingested.get("segments", [])
        if isinstance(segment, dict)
    ) or str(ingested.get("transcription", "") or "")
    return classify_genre(text)


def _gate(ingested: dict, reading: str) -> bool:
    """True when this reading applies to the record as a whole.

    Fails open. A record with no genre, no gates, or an unrecognised
    gate value gets the reading applied: a missing field must never
    switch analysis off silently. Only an explicit "suppressed"
    suppresses.
    """
    gates = _genre_of(ingested).get("gates")
    if not isinstance(gates, dict):
        return True
    return gates.get(reading) != "suppressed"


def _is_directive(segment: dict) -> bool:
    return "imperative" in _values(segment, "clause_mood")


def _is_heading(segment: dict) -> bool:
    return "heading" in _values(segment, "structure")


def _directive_head(segment: dict) -> str:
    heads = _values(segment, "directive_verb")
    return heads[0] if heads else ""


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
        if _is_heading(segment) and not _is_directive(segment):
            lines.append(
                detail + "this is a heading, not a sentence, so no action or "
                "agency reading applies to it."
            )
            continue
        if _is_directive(segment):
            head = _directive_head(segment)
            parts.append(
                f"this is a directive, not a narrated act — "
                f"{('the action is ' + repr(head) + ', ') if head else ''}"
                "the actor is left implicit because the instruction is "
                "what matters, not who carries it out"
            )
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
        if _is_heading(segment) and not _is_directive(segment):
            lines.append(
                f"In {segment.get('text', '')!r}: this is a heading, not a "
                "claim, so no source attribution is applied to it."
            )
        elif _is_directive(segment) or not _gate(ingested, "source_provenance"):
            lines.append(
                f"In {segment.get('text', '')!r}: no source claim was "
                "observed, and none is expected — this reads as a "
                "directive or policy statement, which does not make a "
                "provenance claim, so source attribution is not applied "
                "to it."
            )
        elif claims:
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


SUMMARY_METHOD = (
    "Rule-based template summary (standard library only, not a "
    "language model and not AI): it restates the supplied record "
    "and the annotator's low-confidence labels, sorted by what was "
    "said, what is known, what is inferred, and what remains "
    "unknown. It adds no new knowledge."
)


def _summary(ingested: dict) -> dict:
    """Sum the whole ingested record up in plain words.

    Four buckets, in principle order. "Known" holds only facts about
    the record itself (what was supplied, the tier, the hash) — never
    facts about the event described. Readings of the wording stay in
    "inferred", labelled as inferred. Anything the record cannot
    settle stays in "unknown".
    """
    segments = ingested.get("segments", [])
    said = [segment.get("text", "") for segment in segments if segment.get("text")]
    if not said:
        said = ["No transcription segments were supplied, so there is nothing quoted to sum up."]

    tier = ingested.get("best_evidence", {})
    # Caller-supplied labels are claims, not facts: quote them and
    # mark them unverified, so the known bucket never speaks a
    # caller's assertion in the tool's own voice.
    supplied = (
        f"The record was supplied with source claim "
        f"{ingested.get('source_claim')!r}"
        if ingested.get("source_claim")
        else "The record was supplied with no source claim"
    )
    if ingested.get("supplied_by"):
        supplied += f" by {ingested['supplied_by']!r}"
    supplied += (
        " (as supplied, not verified), with "
        f"{len(segments)} transcribed segment(s)."
    )
    known = [
        supplied,
        f"Best-evidence tier {tier.get('tier')}"
        + (f" — {tier['tier_label']}" if tier.get("tier_label") else "")
        + ".",
    ]
    if ingested.get("file_hash"):
        source = ingested.get("file_hash_source") or "as supplied by the caller — not checked against a file"
        known.append(f"An image file SHA-256 is recorded ({source}).")
    else:
        known.append("No image file hash was supplied or computed.")
    missing = ingested.get("missing")
    if isinstance(missing, list) and missing:
        known.append(
            "Missing or flagged in the record: "
            + "; ".join(str(item) for item in missing)
            + "."
        )
    known.append(
        "Nothing in this record independently supports or disputes "
        "the claims in the text."
    )

    claims = sorted(
        {
            claim
            for segment in segments
            for claim in _values(segment, "source_attribution")
            if claim != "unknown"
        }
    )
    modalities = sorted(
        {m for segment in segments for m in _values(segment, "modality")}
    )
    verbs = sorted(
        {v for segment in segments for v in _values(segment, "verb_semantics")}
    )
    inferred = []
    if claims:
        inferred.append(
            "Inferred, not established: across the segments, source "
            "claims observed include "
            + ", ".join(claims)
            + " (readings of the wording, at low confidence; see "
            "Information source for which segment carries which claim)."
        )
    elif not _gate(ingested, "source_provenance"):
        inferred.append(
            "Inferred, not established: source attribution was not "
            "applied to this record. It reads as a directive document, "
            "which states what should happen rather than how anything "
            "is known, so a missing source claim here is the form, not "
            "a gap."
        )
    else:
        inferred.append(
            "Inferred, not established: no source claim was observed "
            "in the wording."
        )
    if modalities:
        inferred.append(
            "Inferred, not established: across the segments, modality "
            "markers observed include "
            + "; ".join(_MODALITY_WORDS.get(m, m) for m in modalities)
            + " (each marker belongs to its own segment, not the "
            "whole account)."
        )
    if verbs:
        inferred.append(
            "Inferred, not established: across the segments, the "
            "action verbs used include "
            + _plain_verbs(verbs)
            + "."
        )

    unknown = _uncertainty(ingested)
    # The summary is the surface most likely to be extracted on its
    # own, so the human-support pointer travels with it, not only in
    # Next steps: crisis material gets support, not classification.
    unknown.append(
        "If someone in this material is in distress, offer human "
        "support — in the US, call or text 988; if there is immediate "
        "danger, call 911."
    )
    return {
        "method": SUMMARY_METHOD,
        "said": said,
        "known": known,
        "inferred": inferred,
        "unknown": unknown,
    }


def _enforce_minimum(ingested: dict) -> None:
    segments = ingested.get("segments", [])
    text = " ".join(
        str(segment.get("text", ""))
        for segment in segments
        if isinstance(segment, dict)
    ) or str(ingested.get("transcription", "") or "")
    if count_words(text) < MIN_SAMPLE_WORDS:
        raise ValueError(SAMPLE_TOO_SHORT_MESSAGE)


def explain(ingested: dict, enforce_minimum: bool = True) -> dict:
    """Explain one ingested screenshot record.

    Returns the plain-language summary (said / known / inferred /
    unknown) alongside the seven sections. A sample under
    MIN_SAMPLE_WORDS words raises ValueError with
    SAMPLE_TOO_SHORT_MESSAGE, same as ingestion; the explicit
    enforce_minimum=False opt-out is for unit tests and research
    fixtures, and the CLI always enforces.
    """
    if not isinstance(ingested, dict):
        raise ValueError("ingested record must be a dict")
    segments = ingested.get("segments", [])
    if not isinstance(segments, list) or not all(
        isinstance(segment, dict) for segment in segments
    ):
        raise ValueError(
            "ingested record segments must be a list of objects; "
            "re-ingest the record to produce a valid file"
        )
    if not isinstance(ingested.get("best_evidence", {}), dict):
        raise ValueError(
            "ingested record best_evidence must be an object; "
            "re-ingest the record to produce a valid file"
        )
    if enforce_minimum:
        _enforce_minimum(ingested)
    return {
        "screenshot_id": ingested.get("screenshot_id"),
        "principle": PRINCIPLE,
        "document_genre": _genre_of(ingested),
        "summary": _summary(ingested),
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
        "both_sides": _both_sides(ingested),
        "writing_profile": _writing_profile(ingested),
        "next_steps": _next_steps(ingested),
        "limits": LIMITS,
        "guardrail": GUARDRAIL,
    }


def compare(
    first: dict, second: dict, enforce_minimum: bool = True
) -> dict:
    """Explain narrative changes between two ingested records.

    Segments are aligned in order. Reported differences are observed
    differences in source attribution, modality, and verbs — never
    evidence of deception, and never a credibility judgment.
    """
    if not isinstance(first, dict) or not isinstance(second, dict):
        raise ValueError("both records must be dicts")
    if enforce_minimum:
        _enforce_minimum(first)
        _enforce_minimum(second)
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
    for label, record in (("first", first), ("second", second)):
        genre = _genre_of(record)
        if genre.get("gates", {}).get("source_provenance") == "suppressed":
            changes.append(
                f"Note: the {label} record reads as a directive document "
                f"({genre.get('primary')}), so its source claims were not "
                "being assessed. Comparing source claims between accounts is "
                "designed for two accounts of the same event, not for two "
                "policy documents."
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
    lines = [f"Record {screenshot_id}", ""]
    summary = explanation.get("summary")
    if summary:
        lines.append("Summary:")
        lines.append(f"  {summary.get('method', SUMMARY_METHOD)}")
        for label, key in (
            ("What was said", "said"),
            ("What is known", "known"),
            ("What is inferred", "inferred"),
            ("What remains unknown", "unknown"),
        ):
            lines.append(f"  {label}:")
            items = summary.get(key, [])
            if items:
                for item in items:
                    lines.append(f"    - {item}")
            else:
                lines.append("    - Nothing to show here.")
        lines.append("")
    genre = explanation.get("document_genre")
    if genre:
        lines.append("Document genre (layer 0):")
        scores = genre.get("scores", [])
        primary = genre.get("primary")
        primary_score = next(
            (entry["score"] for entry in scores if entry["genre"] == primary), 0.0
        )
        lines.append(
            f"  Primary: {primary} ({primary_score:.2f}), "
            f"confidence {genre.get('confidence')}; "
            f"mixed: {'yes' if genre.get('mixed') else 'no'}."
        )
        if scores:
            lines.append(
                "  Scores, highest first: "
                + "; ".join(
                    f"{entry['genre']} {entry['score']:.2f}"
                    + (" (primary)" if entry["genre"] == primary else "")
                    for entry in scores
                )
                + "."
            )
        signals = genre.get("signals", {})
        lines.append(
            "  Surface signals: "
            f"{signals.get('lines', 0)} lines, "
            f"{signals.get('bullet_lines', 0)} bullet lines, "
            f"{signals.get('heading_lines', 0)} heading lines, "
            f"{signals.get('imperative_lines', 0)} directive lines, "
            f"{signals.get('question_lines', 0)} questions, "
            f"{signals.get('word_tokens', 0)} word tokens."
        )
        gates = genre.get("gates", {})
        lines.append(
            "  Readings: source attribution "
            f"{gates.get('source_provenance', 'applied')}; "
            f"agency omission {gates.get('agency_omission', 'applied')}; "
            f"imperative action {gates.get('imperative_action', 'applied')}."
        )
        for note in genre.get("notes", []):
            lines.append(f"  - {note}")
        lines.append("")
    for heading, key in SECTIONS:
        lines.append(f"{heading}:")
        items = explanation.get(key, [])
        if items:
            for item in items:
                lines.append(f"  - {item}")
        else:
            lines.append("  - Nothing to show here.")
        lines.append("")
    both_sides = explanation.get("both_sides")
    if both_sides:
        lines.append("Both sides — competing explanations, not a verdict:")
        lines.append(f"  {both_sides.get('note', BOTH_SIDES_NOTE)}")
        for entry in both_sides.get("patterns", []):
            lines.append(
                f"  - {entry['pattern']} "
                f"({entry['observed_segments']} of "
                f"{both_sides.get('total_segments', '?')} segments):"
            )
            for explanation_line in entry["explanations"]:
                lines.append(f"      {explanation_line}")
            lines.append(f"      {entry['discriminating_context']}")
        lines.append(f"  {both_sides.get('analyst_frame', ANALYST_FRAME)}")
        lines.append("")
    profile = explanation.get("writing_profile")
    if profile:
        lines.append("Writing-pattern profile (strengths and weaknesses):")
        lines.append(f"  {profile.get('note', PROFILE_NOTE)}")
        lines.append("  Strengths:")
        for item in profile.get("strengths", []):
            lines.append(f"    - {item}")
        lines.append("  Weaknesses:")
        for item in profile.get("weaknesses", []):
            lines.append(f"    - {item}")
        for item in profile.get("not_assessed", []):
            lines.append(f"  Not assessed: {item}")
        layer = profile.get("stylometry_layer") or {}
        if layer:
            lines.append("  Stylometry layer (action verbs, pronouns):")
            observed = layer.get("observed")
            if observed:
                lines.append(
                    "    Observed: "
                    f"{observed['pronoun_total']} pronouns "
                    f"(first-person singular share "
                    f"{observed['first_person_singular_share_of_pronouns']}, "
                    f"third-person share "
                    f"{observed['third_person_share_of_pronouns']}); "
                    f"third-person-action segments "
                    f"{observed['third_person_action_segments']} of "
                    f"{observed['prose_segments']}; verb abstraction "
                    f"{observed['verb_abstraction_counts']}."
                )
            for item in layer.get("inferred", []):
                lines.append(f"    Inferred: {item}")
            for item in layer.get("unknown", []):
                lines.append(f"    Unknown: {item}")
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
    try:
        if args.compare:
            second = json.loads(
                Path(args.compare).read_text(encoding="utf-8")
            )
            print(render_comparison_text(compare(first, second)), end="")
        else:
            print(render_text(explain(first)), end="")
    except ValueError as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
