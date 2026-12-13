"""Rule-based annotation for the allegation-linguistics corpus.

Demo annotator, not a validated analysis. It matches verb lists and
surface patterns from docs/forensic-linguistic-provenance.md and
labels what it finds. Every annotation it emits is marked
annotator_id="rule-based-demo" and confidence="low".

Layers (kept separate, joinable at analysis time):
  verb_semantics, verb_abstraction, pronoun_reference, agency,
  tense_aspect, modality, source_attribution, part_of_speech,
  stylometry, evidential_status, clause_mood, directive_verb,
  structure

Pronoun reference and verb abstraction are observed textual
positioning only. A low first-person-singular share is not a
deception, trauma, diagnosis, or credibility reading: the same
distribution is produced by genre convention, fictional framing,
emotion regulation, audience, and ordinary narrative focus on
other people. See docs/stylometry-action-pronouns.md.

clause_mood exists because imperatives are actions. A parser that only
looks for subject-verb-object reports "no action verb observed" for
"Revoke credentials", which is backwards: a directive is the most
direct statement of action a text can make. It also explains a
silence: in "revoke credentials" the actor is omitted by convention,
not withheld, so the agency layer must not read it as a meaningful
omission. Genre gating (corpus/scripts/document_genre.py) uses this.

spaCy is planned, not yet wired in: this annotator is rule-based
only. When spaCy is added, it should replace the part_of_speech
heuristic below, not the codebook categories.
Standard library only.
"""

import re

from .document_genre import directive_verb as _directive_verb
from .document_genre import is_heading as _is_heading

# Verb categories from docs/forensic-linguistic-provenance.md §2.
VERB_CATEGORIES = {
    "physical_action": {"grabbed", "struck", "followed", "took", "entered", "left"},
    "communication": {"said", "texted", "threatened", "told", "mentioned", "repeated"},
    "mental_state": {"believed", "knew", "suspected", "thought", "assumed", "realized"},
    "causation": {"caused", "forced", "prevented", "allowed"},
    "movement": {"entered", "left", "approached"},
    "intentionality": {"planned", "intended", "attempted"},
    "perception": {"saw", "heard", "noticed", "felt"},
    # "heard" is added to epistemic only in the "heard that" context
    # (see _verb_categories); listing it here double-counted bare heard.
    "epistemic": {"learned", "discovered"},
}

# A verb can sit in more than one category by design (see the doc):
# classify by function in context, not by word form alone.
# "heard" is perception in "I heard the door" and epistemic-source
# in "I heard that he took the phone". This demo uses the simplest
# disambiguation: "heard that" -> epistemic, bare "heard" -> perception.
_EPISTEMIC_HEARD = re.compile(r"\bheard that\b", re.IGNORECASE)

# Verb abstraction, after Semin & Fiedler's linguistic category
# model (descriptive action verbs < interpretive action verbs <
# state verbs < adjectives). This is a disclosed heuristic mapping
# of the verb lists above onto the first three levels, not a
# validated LCM coding: adjectives are not coded, and a verb's
# level in context can differ from its list membership.
VERB_ABSTRACTION = {
    "descriptive_action": {"physical_action", "movement"},
    "interpretive_action": {"communication", "causation", "intentionality"},
    "state": {"mental_state", "perception", "epistemic"},
}

# Pronoun reference classes. "her" is counted third-person whether
# object or possessive; dummy "it" is impersonal, not a person.
# Contractions keep their pronoun ("i'm" is first-person singular).
PRONOUN_CLASSES = {
    "first_person_singular": {
        "i", "me", "my", "mine", "myself",
        "i'm", "i've", "i'll", "i'd",
    },
    "first_person_plural": {
        "we", "us", "our", "ours", "ourselves",
        "we're", "we've", "we'll", "we'd", "let's",
    },
    "second_person": {
        "you", "your", "yours", "yourself", "yourselves",
        "you're", "you've", "you'll", "you'd", "y'all",
    },
    "third_person": {
        "he", "she", "they", "him", "her", "them", "his", "hers",
        "their", "theirs", "himself", "herself", "themselves", "themself",
        "he's", "she's", "they're", "they've", "they'll", "they'd",
        "he'll", "she'll",
    },
    "impersonal": {"it", "its", "itself", "it's", "it'll", "one", "one's", "oneself"},
}

MODALITY_MARKERS = {
    # "deliberately" is intent, not certainty — it belongs to the
    # intentionality verb category, not to epistemic modality.
    "certain": {"definitely", "certainly", "clearly"},
    "possible": {"probably", "maybe", "possibly", "might", "could"},
    "intended": {"intended", "planned", "meant to", "deliberately"},
    "hypothetical": {"if", "would", "suppose"},
}

# Function words, for the stylometry layer (type-token ratio and
# function-word frequency per segment). Computed, never assigned.
FUNCTION_WORDS = {
    "i", "we", "he", "she", "it", "they", "the", "a", "an", "and", "or",
    "but", "of", "to", "in", "on", "at", "that", "this", "is", "was",
    "were", "am", "are", "not", "no", "my", "his", "her", "their",
}

_PRONOUN_ACTOR = re.compile(r"^\s*(I|we|he|she|they)\b", re.IGNORECASE)
_PRONOUN_RECIPIENT = re.compile(r"\b(him|her|them|me|us)\b", re.IGNORECASE)

# Order matters: "I heard that ..." must reach the hearsay pattern
# before the firsthand pattern matches bare "I heard".
SOURCE_PATTERNS = [
    (re.compile(r"\b(told me|heard that|someone (said|told))\b", re.IGNORECASE), "hearsay claimed"),
    (re.compile(r"\b(I|we)\s+(thought|believed|suspected|assumed)\b", re.IGNORECASE), "inference"),
    (re.compile(r"\b(I|we)\s+(saw|heard|noticed|felt)\b", re.IGNORECASE), "firsthand claimed"),
]

_WORD = re.compile(r"[A-Za-z']+")


def _verb_categories(word, segment):
    lower = word.lower()
    cats = set()
    for category, words in VERB_CATEGORIES.items():
        if lower in words:
            cats.add(category)
    if lower == "heard" and _EPISTEMIC_HEARD.search(segment):
        cats.discard("perception")
        cats.add("epistemic")
    return sorted(cats)


def _modality(segment):
    lower = segment.lower()
    found = set()
    for label, markers in MODALITY_MARKERS.items():
        # Word boundaries: substring matching fired on "life" (if),
        # "mighty" (might), and "unplanned" (planned).
        if any(re.search(rf"\b{re.escape(m)}(?:n't)?\b", lower) for m in markers):
            found.add(label)
    return sorted(found)


def _source_attribution(segment):
    # Quoted firsthand is hearsay for this writer; hypothetical
    # firsthand ("If I saw him tomorrow") claims no observation.
    _speech = r"(said|told|reported|whispered|replied|added)"
    if re.search(r"[\"“'][^\"”']*\b(I|we)\s+(saw|heard|noticed|felt)\b[^\"”']*[\"”']\s*,?\s*\w+\s+" + _speech + r"\b", segment, re.IGNORECASE):
        return "hearsay claimed"
    if re.search(r"\b\w+\s+" + _speech + r"\b[^\"“']*[\"“'][^\"”']*\b(I|we)\s+(saw|heard|noticed|felt)\b", segment, re.IGNORECASE):
        return "hearsay claimed"
    if re.match(r"\s*(what if|suppose)\b[^.!?]*\b(I|we)\s+(saw|heard|noticed|felt)\b", segment, re.IGNORECASE):
        return "unknown"
    if re.match(r"\s*if\b[^.!?]*\b(I|we)\s+(saw|heard|noticed|felt)\b[^.!?]*\b(tomorrow|would)\b", segment, re.IGNORECASE):
        return "unknown"
    for pattern, label in SOURCE_PATTERNS:
        if pattern.search(segment):
            return label
    return "unknown"


def _tense_aspect(segment):
    lower = segment.lower()
    labels = set()
    if re.search(r"\b(was|were|had|took|entered|left|said|threatened)\b", lower):
        labels.add("past")
    if re.search(r"\b(will|going to)\b", lower):
        labels.add("future")
    # A participle after a form of "be": "is running", "was leaving".
    # (An earlier draft used \b(ing)\b, which only matches the
    # standalone word "ing" — that made "ongoing" unreachable.)
    if re.search(r"\b(is|am|are|was|were)\b.*\b\w+ing\b", lower):
        labels.add("ongoing")
    return sorted(labels) or ["unspecified"]


def _agency(segment):
    """Heuristic agency labels. Rule-based demo only.

    The grammatical subject pronoun is treated as the actor; an
    object pronoun is treated as the recipient. First-person
    perception/mental-state verbs mark the writer as experiencer.
    """
    labels = set()
    if _PRONOUN_ACTOR.search(segment):
        labels.add("actor")
    if _PRONOUN_RECIPIENT.search(segment):
        labels.add("recipient")
    if re.search(r"\b(I|we)\s+(saw|heard|noticed|felt|thought|believed|suspected)\b", segment, re.IGNORECASE):
        labels.add("experiencer")
    return sorted(labels) or ["unspecified"]


def _stylometry(segment):
    """Computed stylometry values for one segment.

    Type-token ratio and function-word share. These are measurements,
    not labels — they describe the text, they do not classify it.
    """
    words = [w.lower().strip("'") for w in _WORD.findall(segment.replace("\u2019", "'"))]
    words = [w for w in words if w]
    if not words:
        return []
    ttr = len(set(words)) / len(words)
    fn_share = sum(1 for w in words if w in FUNCTION_WORDS) / len(words)
    return [
        f"type_token_ratio:{ttr:.2f}",
        f"function_word_share:{fn_share:.2f}",
    ]


def annotate_segment(segment):
    """Annotate one segment. Returns a list of annotation dicts.

    Each dict: {category, value, annotator_id, confidence}.
    Source attribution and evidential status are separate layers:
    a firsthand-source claim is NOT automatically corroborated.

    Layers emitted here: verb_semantics, verb_abstraction,
    pronoun_reference, agency, tense_aspect,
    modality, source_attribution, part_of_speech, stylometry,
    evidential_status (always "unavailable"), plus structure:heading
    for a heading line, and clause_mood plus directive_verb when the
    segment is an imperative.
    Not emitted: narrative_structure and transformation — those
    need human annotation (narrative structure) or version-level
    data (transformation), not segment rules.
    """
    annotations = []
    words = [w.strip("'") for w in _WORD.findall(segment.replace("\u2019", "'"))]
    words = [w for w in words if w]

    # part_of_speech: heuristic only — a word in the verb lists is
    # tagged VERB. spaCy, when wired in, should replace this.
    verb_words = {w.lower() for cat in VERB_CATEGORIES.values() for w in cat}
    for word in words:
        if word.lower() in verb_words:
            annotations.append({
                "category": "part_of_speech",
                "value": f"VERB:{word.lower()}",
                "annotator_id": "rule-based-demo",
                "confidence": "low",
            })

    for word in words:
        for category in _verb_categories(word, segment):
            annotations.append({
                "category": "verb_semantics",
                "value": f"{category}:{word.lower()}",
                "annotator_id": "rule-based-demo",
                "confidence": "low",
            })

    for word in words:
        lower = word.lower()
        for level, categories in VERB_ABSTRACTION.items():
            if categories & set(_verb_categories(word, segment)):
                annotations.append({
                    "category": "verb_abstraction",
                    "value": f"{level}:{lower}",
                    "annotator_id": "rule-based-demo",
                    "confidence": "low",
                })
    for word in words:
        lower = word.lower()
        for pronoun_class, forms in PRONOUN_CLASSES.items():
            if lower in forms:
                annotations.append({
                    "category": "pronoun_reference",
                    "value": f"{pronoun_class}:{lower}",
                    "annotator_id": "rule-based-demo",
                    "confidence": "low",
                })

    for label in _agency(segment):
        annotations.append({
            "category": "agency",
            "value": label,
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })

    # Imperative mood: the head verb of a directive, if the segment
    # reads as one. Emitted as its own layer so the agency and source
    # layers can be gated on it without re-parsing the text.
    # Structure: a heading is not a sentence, so no action, agency, or
    # source reading applies to it. Without this, "## Scope" is scored
    # as a segment with an omitted actor, which is true and useless.
    if _is_heading(segment):
        annotations.append({
            "category": "structure",
            "value": "heading",
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })

    head_verb = _directive_verb(segment)
    if head_verb:
        annotations.append({
            "category": "clause_mood",
            "value": "imperative",
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })
        annotations.append({
            "category": "directive_verb",
            "value": head_verb,
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })

    for value in _stylometry(segment):
        annotations.append({
            "category": "stylometry",
            "value": value,
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })

    for label in _modality(segment):
        annotations.append({
            "category": "modality",
            "value": label,
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })

    for label in _tense_aspect(segment):
        annotations.append({
            "category": "tense_aspect",
            "value": label,
            "annotator_id": "rule-based-demo",
            "confidence": "low",
        })

    annotations.append({
        "category": "source_attribution",
        "value": _source_attribution(segment),
        "annotator_id": "rule-based-demo",
        "confidence": "low",
    })

    # Evidential status is deliberately NOT inferred from the text.
    annotations.append({
        "category": "evidential_status",
        "value": "unavailable",
        "annotator_id": "rule-based-demo",
        "confidence": "low",
    })

    return annotations


def annotate_text(text):
    """Annotate every segment of a normalized text."""
    from .normalize import split_segments

    result = []
    for i, segment in enumerate(split_segments(text)):
        result.append({
            "sequence_number": i,
            "text": segment,
            "annotations": annotate_segment(segment),
        })
    return result
