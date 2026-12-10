"""Layer 0: document genre classification.

Runs before the evidentiary layers, because the questions differ by
genre. "How do you know?" is the central question for a witness
statement and an irrelevant one for "Rotate credentials after
exposure." Applying one evidentiary frame to every text produces
artifacts that describe the parser rather than the writer: a policy
document full of imperative bullets looks like a narrative with the
actors removed, and every bullet looks like a segment that failed to
state a source.

What this module does: reads *surface form only* — bullet and heading
density, imperative mood, pronoun counts, modal counts, phrase
markers — and scores eight genres. It reports the top genre, a
confidence, whether the text looks mixed, the scores, the raw signal
counts, and the gates that follow from the reading.

What this module does NOT do, stated plainly:

- No language model, no training data, no validated classifier. It is
  a weighted rule set. The weights were chosen by reading documents,
  not fitted to a labelled corpus, and nothing here is calibrated.
- It does not identify a genre the way a reader does. It counts
  surface cues. Narrative and testimony are separated only by
  reported speech and sequence markers, and the two are expected to
  be confused on short or dialogue-heavy text.
- It never establishes anything about the writer. Genre is a property
  of a text, not of a person.

The gates are the point. A directive genre (policy, procedure,
instruction) suppresses source-attribution and agency-omission
readings, because an omitted actor in "revoke credentials" is the
convention of the form, not a signal about the account. Per-segment
directive detection applies the same suppression inside a mixed
document, which is the common case: reflection plus policy plus
educational material in one file.

Naming: this is called *genre* rather than *document type* because
the corpus already uses `document_type` for a document's role in the
corpus (baseline, first_account, retelling, transformation). The two
are different questions and must not be conflated.

Standard library only.
"""

import itertools
import re

# Fixed order. Ties are broken by this order (first wins), in both
# this module and the JavaScript port, so output is deterministic.
GENRE_TYPES = (
    "narrative",
    "testimony",
    "policy",
    "procedure",
    "instruction",
    "argument",
    "research",
    "reflection",
)

# Near-neighbour genres share a family. "Mixed" is judged across
# families, not across neighbours: narrative and testimony always
# score close together on the same text, and calling every witness
# statement "mixed" would be noise rather than a finding.
GENRE_FAMILIES = {
    "narrative": "account",
    "testimony": "account",
    "policy": "directive",
    "procedure": "directive",
    "instruction": "directive",
    "argument": "exposition",
    "research": "exposition",
    "reflection": "reflection",
}

# Base-form verbs that open a directive. Base forms only: "reported"
# is not "report", so a past-tense narrative does not trip this.
IMPERATIVE_VERBS = frozenset(
    {
        "revoke", "preserve", "notify", "rotate", "document", "verify", "log",
        "contain", "escalate", "avoid", "use", "keep", "ensure", "confirm",
        "review", "report", "contact", "record", "store", "delete", "remove",
        "check", "update", "enable", "disable", "require", "limit", "restrict",
        "monitor", "test", "apply", "follow", "treat", "assume", "consider",
        "close", "open", "send", "share", "collect", "retain", "protect",
        "encrypt", "audit", "approve", "reject", "stop", "start", "define",
        "describe", "list", "name", "identify", "assess", "evaluate",
        "establish", "maintain", "separate", "isolate", "recover", "restore",
        "inform", "brief", "note", "disclose", "suspend", "terminate",
        "remediate", "patch",
    }
)

# Words that make a following token the head of a directive without
# themselves being one: "do not revoke", "never share", "always log".
_DIRECTIVE_PREFIXES = frozenset({"do", "don't", "never", "always"})

# A head token that is really a noun or a pronoun, not a directive:
# "use of force", "you must rotate", "this requires review".
_NON_VERB_HEADS = frozenset(
    {
        "the", "a", "an", "this", "that", "these", "those", "it", "they",
        "we", "i", "he", "she", "you", "his", "her", "their", "our", "my",
        "its", "there", "not", "of",
    }
)

_BULLET = re.compile(r"^[ \t]*([-*\u2022\u2023\u00b7]|[0-9]{1,2}[.)])[ \t]+")
_HEADING_MARK = re.compile(r"^[ \t]*#{1,6}[ \t]+")
_WORD = re.compile(r"[A-Za-z']+")
_ASCII_EDGE = "[A-Za-z0-9_]"

_TOKEN_GROUPS = {
    "first_person": (
        "i", "my", "me", "myself", "i'm", "i've", "i'd", "i'll",
    ),
    "second_person": (
        "you", "your", "yours", "yourself", "you're", "you'll", "you've",
    ),
    "deontic": (
        "should", "must", "shall", "required", "ensure", "never", "always",
        "mandatory", "obligated", "prohibited",
    ),
    "perception": (
        "saw", "heard", "noticed", "felt", "watched", "observed", "smelled",
        "smelt", "touched", "looked", "listened",
    ),
    "sequence": (
        "then", "after", "later", "next", "before", "while", "during",
        "eventually", "afterwards", "finally", "meanwhile",
    ),
    "reported": ("said", "told", "stated", "claimed", "mentioned", "alleged"),
    "argument": (
        "because", "therefore", "thus", "hence", "however", "moreover",
        "furthermore", "consequently", "implies", "suggests", "conclusion",
        "premise", "whereas",
    ),
    "research": (
        "study", "studies", "research", "literature", "dataset", "hypothesis",
        "findings", "methodology", "citation", "abstract", "peer", "empirical",
    ),
    "abstract": (
        "authorization", "authorisation", "boundary", "boundaries", "evidence",
        "risk", "control", "framework", "policy", "procedure", "process",
        "requirement", "governance", "retention", "incident", "escalation",
        "credential", "credentials", "stakeholder", "stakeholders", "protocol",
        "compliance", "scope", "permission", "permissions", "disclosure",
        "integrity", "custody", "accountability", "responsibility", "authority",
        "oversight", "containment",
    ),
}

_PAST_VERBS = frozenset(
    {
        "saw", "heard", "was", "were", "had", "went", "did", "noticed", "felt",
        "told", "found", "watched", "observed", "remember", "remembered",
        "said", "knew", "thought", "realized", "realised", "learned",
        "learnt", "came", "got", "took", "left", "arrived", "met", "spoke",
        "asked", "wrote", "read", "called", "texted", "sent", "tried",
        "started", "began", "decided",
    }
)

_PHRASE_GROUPS = {
    "reflection": (
        "i tend to", "i have been", "i've been", "i notice", "i wonder",
        "i think", "i realise", "i realize", "looking back", "in hindsight",
        "i keep", "i find myself", "i am trying", "i'm trying", "over time",
    ),
    "argument": (
        "on the other hand", "which means", "in other words", "for example",
        "for instance", "as a result",
    ),
    "research": (
        "et al", "according to", "research shows", "studies show",
        "for further reading",
    ),
}

# Per-genre weights: (feature, weight, scale). A term contributes
# weight * min(feature / scale, 1.0); negative weights are
# counter-evidence. Sum in table order, floor at zero, then map
# through a saturating curve so no single genre pins at 1.0 and the
# margins between genres stay meaningful.
_WEIGHTS = {
    "narrative": (
        ("past_first_person", 0.9, 0.03),
        ("perception", 0.5, 0.02),
        ("first_person", 0.4, 0.06),
        ("sequence", 0.3, 0.03),
        ("bullet", -0.4, 0.30),
        ("imperative", -0.3, 0.30),
    ),
    "testimony": (
        ("past_first_person", 0.9, 0.03),
        ("perception", 0.5, 0.02),
        ("reported", 0.5, 0.02),
        ("first_person", 0.2, 0.06),
        ("bullet", -0.4, 0.30),
        ("imperative", -0.3, 0.30),
    ),
    "policy": (
        ("imperative", 1.2, 0.35),
        ("deontic", 0.9, 0.02),
        ("abstract", 0.7, 0.03),
        ("heading", 0.4, 0.25),
        ("bullet", 0.3, 0.35),
        ("past_first_person", -0.8, 0.02),
        ("first_person", -0.6, 0.04),
    ),
    "procedure": (
        ("imperative", 1.1, 0.40),
        ("bullet", 0.8, 0.40),
        ("sequence", 0.6, 0.03),
        ("abstract", 0.5, 0.04),
        ("heading", 0.3, 0.30),
        ("past_first_person", -0.8, 0.02),
    ),
    "instruction": (
        ("imperative", 1.0, 0.30),
        ("second_person", 1.0, 0.03),
        ("bullet", 0.5, 0.30),
        ("deontic", 0.4, 0.03),
        ("past_first_person", -0.6, 0.02),
    ),
    "argument": (
        ("argument", 0.9, 0.02),
        ("abstract", 0.5, 0.04),
        ("heading", 0.3, 0.30),
        ("deontic", 0.2, 0.03),
        ("bullet", -0.5, 0.30),
    ),
    "research": (
        ("research", 1.0, 0.02),
        ("abstract", 0.5, 0.03),
        ("heading", 0.4, 0.25),
        ("argument", 0.2, 0.03),
        ("first_person", -0.3, 0.06),
    ),
    "reflection": (
        ("reflection", 1.1, 0.015),
        ("first_person", 0.8, 0.05),
        ("past_first_person", 0.4, 0.03),
        ("sequence", 0.3, 0.03),
        ("perception", -0.5, 0.02),
        ("reported", -0.5, 0.02),
        ("imperative", -0.5, 0.30),
        ("abstract", -0.4, 0.04),
    ),
}

_SATURATION = 1.5

METHOD = (
    "Layer 0 genre read: a weighted rule set over surface form only "
    "(bullet and heading density, imperative mood, pronoun and modal "
    "counts, phrase markers). No language model, no training data, "
    "no calibration. It says what kind of text this looks like, so "
    "the evidentiary readings below can be chosen to fit."
)


def _round2(value):
    """Two decimals, half-even — same rule as the rest of the repo."""
    return round(value, 2)


def _phrase_count(lowered, phrase):
    """Occurrences of a phrase, with ASCII-only word edges so the
    count matches the JavaScript port exactly."""
    pattern = (
        "(?<!"
        + _ASCII_EDGE
        + ")"
        + re.escape(phrase)
        + "(?!"
        + _ASCII_EDGE
        + ")"
    )
    return len(re.findall(pattern, lowered))


def strip_marker(line):
    """Line with a leading bullet or number marker removed."""
    return _BULLET.sub("", str(line or "")).strip()


def directive_verb(line):
    """The head verb if the line reads as a directive, else "".

    Imperatives are actions. A parser that only looks for
    subject-verb-object will report "no action verb observed" for
    "Revoke credentials", which is exactly backwards: it is the most
    direct statement of action in the text.
    """
    body = strip_marker(line)
    if not body:
        return ""
    tokens = [token.lower() for token in _WORD.findall(body)]
    if not tokens:
        return ""
    first = tokens[0]
    if first in _DIRECTIVE_PREFIXES and len(tokens) > 1:
        index = 1
        if tokens[index] == "not" and len(tokens) > 2:
            index = 2
        candidate = tokens[index]
        if candidate in _NON_VERB_HEADS or candidate in _DIRECTIVE_PREFIXES:
            return ""
        return candidate
    if first in IMPERATIVE_VERBS:
        # "use of force", "review of the incident": a noun phrase.
        if len(tokens) > 1 and tokens[1] == "of":
            return ""
        return first
    return ""


def is_heading(line):
    if _HEADING_MARK.match(line):
        return True
    body = strip_marker(line)
    if not body or len(body.split()) > 8:
        return False
    if body[-1] in ".!?,;:":
        return False
    letters = [char for char in body if char in _ASCII_LETTERS]
    if not letters:
        return False
    if all(char.isupper() for char in letters):
        return True
    words = _WORD.findall(body)
    if len(words) < 2:
        return False
    titled = sum(1 for word in words if word[0].isupper())
    return titled / len(words) >= 0.6


_ASCII_LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _signals(text):
    lines = [line for line in str(text or "").split("\n") if line.strip()]
    lowered = str(text or "").lower()
    tokens = [token.lower() for token in _WORD.findall(str(text or ""))]
    counts = {
        "lines": len(lines),
        "bullet_lines": 0,
        "heading_lines": 0,
        "imperative_lines": 0,
        "question_lines": 0,
        "word_tokens": len(tokens),
    }
    for line in lines:
        if _BULLET.match(line):
            counts["bullet_lines"] += 1
        if is_heading(line):
            counts["heading_lines"] += 1
        if directive_verb(line):
            counts["imperative_lines"] += 1
        if line.rstrip().endswith("?"):
            counts["question_lines"] += 1
    features = {
        "bullet": _share(counts["bullet_lines"], counts["lines"]),
        "heading": _share(counts["heading_lines"], counts["lines"]),
        "imperative": _share(counts["imperative_lines"], counts["lines"]),
        "question": _share(counts["question_lines"], counts["lines"]),
    }
    word_total = counts["word_tokens"]
    for name, group in _TOKEN_GROUPS.items():
        features[name] = _share(
            sum(1 for token in tokens if token in group), word_total
        )
    features["past_first_person"] = _share(
        sum(
            1
            for first, second in itertools.pairwise(tokens)
            if first in ("i", "we") and second in _PAST_VERBS
        ),
        word_total,
    )
    for name, phrases in _PHRASE_GROUPS.items():
        features[name] = _share(
            sum(_phrase_count(lowered, phrase) for phrase in phrases),
            word_total,
        )
    return counts, features


def _share(count, total):
    return (count / total) if total else 0.0


def _score(features, table):
    raw = 0.0
    for feature, weight, scale in table:
        term = min(features.get(feature, 0.0) / scale, 1.0)
        raw += weight * term
    raw = max(raw, 0.0)
    return _round2(raw / (raw + _SATURATION)), raw


MIN_BLOCK_WORDS = 20


def _blocks(text):
    """Paragraph blocks: runs of non-empty lines, separated by blank lines."""
    blocks = []
    current = []
    for line in str(text or "").split("\n"):
        if line.strip():
            current.append(line)
        elif current:
            blocks.append("\n".join(current))
            current = []
    if current:
        blocks.append("\n".join(current))
    return blocks


def _ranked(text):
    """Per-genre scores, ordered by score then by GENRE_TYPES order."""
    _counts, features = _signals(text)
    scored = []
    for genre in GENRE_TYPES:
        score, _raw = _score(features, _WEIGHTS[genre])
        scored.append((genre, score))
    return sorted(scored, key=lambda item: (-item[1], GENRE_TYPES.index(item[0])))


def classify_genre(text, include_blocks=True):
    """Classify one text. Returns the layer-0 reading.

    Document-level scores describe the text as a whole; blocks describe
    the parts. A document can score as one genre overall while half of
    it is a different genre, which is exactly the case this layer
    exists to catch: reflection plus a policy annex reads as neither.
    """
    counts, _features = _signals(text)
    if counts["word_tokens"] == 0:
        return {
            "layer": "0 \u2014 document genre",
            "method": METHOD,
            "primary": "unclassified",
            "confidence": "low",
            "mixed": False,
            "scores": [],
            "signals": counts,
            "blocks": [],
            "gates": _open_gates(),
            "notes": [
                (
                    "No word tokens were found, so no genre reading was "
                    "possible. Every reading below stays open by default "
                    "rather than being switched off on a guess."
                )
            ],
            "runner_up": {"genre": "unclassified", "score": 0.0},
            "margin": 0.0,
        }

    ordered = _ranked(text)
    blocks = _blocks_of(text) if include_blocks else []
    families = {GENRE_FAMILIES[block["primary"]] for block in blocks}
    mixed = len(families) >= 2

    primary = ordered[0][0]
    vote = {}
    if mixed:
        # The whole-text score is an average, and an average of two
        # genres describes neither. Take the genre that covers most of
        # the text instead, so "reflection plus a policy annex" is
        # reported as reflection, not as whichever genre has the
        # densest surface cues per word.
        for block in blocks:
            family = GENRE_FAMILIES[block["primary"]]
            vote[family] = vote.get(family, 0) + block["word_tokens"]
        lead_family = min(vote.items(), key=lambda item: (-item[1], item[0]))[0]
        if GENRE_FAMILIES[primary] != lead_family:
            primary = next(
                genre
                for genre, _score in ordered
                if GENRE_FAMILIES[genre] == lead_family
            )

    top = dict(ordered)[primary]
    family = GENRE_FAMILIES[primary]
    other_family = [
        (genre, score) for genre, score in ordered if GENRE_FAMILIES[genre] != family
    ]
    runner_genre, runner_score = (
        other_family[0] if other_family else ("unclassified", 0.0)
    )
    margin = _round2(top - runner_score)
    if mixed and vote:
        # A score margin is meaningless when the text is two genres, so
        # report the gap between the leading family's share of the
        # words and the next family's share instead.
        total = sum(vote.values())
        shares = sorted(vote.values(), reverse=True)
        lead = shares[0]
        following = shares[1] if len(shares) > 1 else 0
        margin = _round2((lead - following) / total) if total else 0.0
    confidence = _confidence_for(top, margin, counts["word_tokens"])
    if mixed and confidence == "high":
        # Two genres present: the document-level reading cannot be high
        # confidence, whatever the numbers say.
        confidence = "moderate"

    gates = _gates_for(primary, mixed)
    return {
        "layer": "0 \u2014 document genre",
        "method": METHOD,
        "primary": primary,
        "confidence": confidence,
        "mixed": mixed,
        "scores": [
            {"genre": genre, "score": score} for genre, score in ordered if score > 0.0
        ],
        "signals": counts,
        "blocks": blocks,
        "gates": gates,
        "notes": _notes(
            primary, confidence, mixed, ordered, runner_genre, runner_score, blocks
        ),
        "runner_up": {"genre": runner_genre, "score": runner_score},
        "margin": margin,
    }


def _blocks_of(text):
    blocks = []
    for index, block in enumerate(_blocks(text)):
        block_counts, _ = _signals(block)
        if block_counts["word_tokens"] < MIN_BLOCK_WORDS:
            continue
        block_ranked = _ranked(block)
        block_primary, block_score = block_ranked[0]
        other = [
            score
            for genre, score in block_ranked
            if GENRE_FAMILIES[genre] != GENRE_FAMILIES[block_primary]
        ]
        blocks.append(
            {
                "index": index,
                "word_tokens": block_counts["word_tokens"],
                "primary": block_primary,
                "score": block_score,
                "confidence": _confidence_for(
                    block_score,
                    _round2(block_score - (other[0] if other else 0.0)),
                    block_counts["word_tokens"],
                ),
            }
        )
    return blocks


def _confidence_for(top, margin, words):
    if top >= 0.45 and margin >= 0.20 and words >= 150:
        return "high"
    if top >= 0.30 and margin >= 0.08:
        return "moderate"
    return "low"


def _open_gates():
    return {
        "source_provenance": "applied",
        "agency_omission": "applied",
        "imperative_action": "applied",
    }


def _gates_for(primary, mixed):
    """Which readings the document-level genre switches on.

    A directive genre switches off source-attribution and
    agency-omission readings, because an omitted actor in a bullet is
    the convention of the form. A mixed document does not get a
    document-level switch at all: the parts disagree, so gating falls
    to the per-segment directive check, which still applies.
    """
    if mixed:
        return _open_gates()
    if GENRE_FAMILIES.get(primary) == "directive":
        return {
            "source_provenance": "suppressed",
            "agency_omission": "suppressed",
            "imperative_action": "applied",
        }
    return _open_gates()


def _notes(primary, confidence, mixed, ordered, runner_genre, runner_score, blocks):
    notes = []
    if GENRE_FAMILIES.get(primary) == "directive" and not mixed:
        notes.append(
            "Directive genre. Actor omission is the convention of policy and "
            "procedural writing \u2014 'rotate credentials' addresses the operator "
            "implicitly \u2014 so agency omission is not counted as a signal here, "
            "and source attribution is not applied to directive segments. A "
            "missing 'how do you know?' is not a finding in a document that was "
            "never making a provenance claim."
        )
    if primary in ("narrative", "testimony"):
        notes.append(
            "Account genre. Agency, source attribution, and evidence specificity "
            "are the readings that apply: for a witness statement, 'how do you "
            "know?' is the central question."
        )
    if primary == "reflection":
        notes.append(
            "Reflective genre. Provenance questions apply only where the text "
            "makes a claim about the world; 'I tend to overcomplicate things' has "
            "no source to attribute."
        )
    if primary in ("argument", "research"):
        notes.append(
            "Exposition genre. Claim and support are the readings that apply: what "
            "is asserted, what is offered for it, and what is left unsupported."
        )
    if mixed:
        parts = []
        for block in blocks:
            parts.append(
                f"block {block['index']} {block['primary']} ({block['word_tokens']} words)"
            )
        notes.append(
            "Mixed document: the blocks do not share one genre ("
            + "; ".join(parts)
            + "). No document-level gate is applied, because the parts disagree. "
            "Directive segments are still gated individually, and each part should "
            "be read on its own terms rather than under one evidentiary frame."
        )
    if confidence == "low":
        notes.append(
            "Low confidence. The surface signals are weak or in conflict, so the "
            "gates below are defaults, not findings."
        )
    notes.append(
        "Narrative and testimony are separated only by reported speech and sequence "
        "markers, so expect those two to be confused on short or dialogue-heavy text."
    )
    notes.append(
        "Genre is a property of a text, not of the writer. A misclassification "
        "changes which questions get asked, not what is true."
    )
    return notes
