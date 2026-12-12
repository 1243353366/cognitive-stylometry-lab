# Stylometry layer: action verbs and pronoun distancing

> Observed / inferred / unknown, applied to this layer itself.
> Observed: pronoun-class counts and shares, action-verb category
> counts, verb-abstraction counts, third-person-action segments.
> Inferred: competing explanations, ordinary first, none selected.
> Unknown: deception, trauma, diagnosis, sincerity, credibility —
> always, and never estimated. No distancing score exists in this
> lab, under any name. All examples below are synthetic.

## 1. What is measured

Per segment, the annotator (`corpus/scripts/annotate.py`, mirrored
in `worker/src/engine.js`) emits two new layers:

- `pronoun_reference` — each pronoun token classified
  first-person singular / first-person plural / second-person /
  third-person / impersonal. Contractions keep their pronoun
  ("i'm" is first-person singular). Dummy "it" is impersonal.
- `verb_abstraction` — each listed verb mapped onto descriptive
  action / interpretive action / state, after Semin & Fiedler's
  linguistic category model (descriptive action verbs <
  interpretive action verbs < state verbs < adjectives; Semin &
  Fiedler 1988, 1991). This is a disclosed heuristic mapping of
  the existing verb lists, not validated LCM coding: adjectives
  are not coded, and a verb's level in context can differ.

The writing profile aggregates prose segments into
`stylometry_layer`: pronoun counts and shares, action-verb counts
by semantic category, abstraction counts, third-person-action segments
(third-person pronoun co-occurring with a descriptive/interpretive
action verb, no first-person pronoun — co-occurrence only: the
third-person pronoun may be recipient or possessive, a
second-person actor does not block the count, and one first-person
pronoun anywhere in a long segment zeroes it, so segmentation
choices manufacture or erase counts), and first-person experiencer segments.

Genre gate: directive genre is `not_assessed`. In policy and
procedural writing, omitted actors and second-person address are
the convention of the form; counting them as distancing would
manufacture a finding from a formatting rule. Headings and
directive segments are excluded from the aggregate.

## 2. What the research actually supports

- **Function words carry signal, modestly.** Pronouns and other
  function words reflect how ideas are conveyed and mark the
  speaker's relationship to topic and audience (Pennebaker,
  Slatcher & Chung 2005; Pennebaker, Mehl & Niederhoffer 2003).
  First-person singular use indicates self-focus in aggregate
  studies. Aggregate is the operative word.
- **Reduced "I" can be healthy regulation.** Instructing people
  to stop using first-person singular pronouns and present-tense
  verbs downregulates negative emotion, ostensibly by increasing
  psychological distance (Nook 2023; Orvell et al. 2019; Kross et
  al. 2014, 2017, Affective Science 2024,
  DOI 10.1007/s42761-024-00269-7). The same surface pattern that
  deception research calls distancing is, in regulation research,
  a coping success.
- **Deception meta-analysis: small, moderated, group-level.**
  Hauch et al. (2015), 44 studies, 11,680 accounts: deceptive
  accounts on average distanced more (fewer first-person
  pronouns), with effects moderated by event type, involvement,
  emotional valence, interaction intensity, and motivation.
  A group average over thousands of accounts does not classify
  one account, and this lab does not try.
- **Pronoun-personality shortcuts fail.** Carey et al. (2015),
  4,811 people, five labs: narcissism is near-unrelated to
  first-person singular pronoun use (see reading-list.md). The
  folk reading "lots of I = self-absorbed" is not supported.
- **Verb abstraction transmits interpretation.** Descriptive
  action verbs ("hit") describe concrete behavior; interpretive
  action verbs ("hurt") add valence and implied motive; state
  verbs ("hates") attribute enduring internal states (Semin &
  Fiedler 1988, 1991). Abstraction level changes what a reader
  infers about stability and blame, whether or not the writer
  intended that inference.

## 3. Tie to fiction/myth as medium

Third-person-action segments are the mechanical shadow of the
mechanism in `docs/fiction-myth-medium.md`: action carried by a
third-person character, no first-person pronoun in the segment.
That pattern is *consistent with* fictional framing. It is also
consistent with ordinary narrative about other people, news
writing, history, a witness describing someone else, and a
thousand other ordinary causes. The layer therefore reports the
count and lists the explanations; it never maps a character back
to the author, never treats a villain's verbs as the author's
intent, and never converts displacement into a confession. A
character mirror is not a confession — now with counts attached,
which makes the guardrail more necessary, not less.

## 4. Synthetic extremes: how this could be misused

Uncomfortable honesty, synthetic only. Each example is invented;
none describes a real person. The point is to show the misuse
path so the guardrail is understood, not decorative.

### Extreme A — the same distribution, four causes

Synthetic text, first-person singular share of pronouns = 0.00,
third-person share = 1.00 (7 of 7 pronouns), third-person-action
segments = 5 of 5:

> "He entered the room. He took the phone. She followed him.
> They threatened her. He left."

A distancing score would call this maximally distanced. The
identical distribution is produced by: (1) a novelist writing a
scene; (2) a witness accurately describing other people, which
is the job; (3) a person regulating emotion by writing in third
person, which experiments associate with *successful* regulation;
(4) a deceptive account in a laboratory paradigm, on group
average, slightly. One distribution, four causes, no surface
feature in the counts separates them. Anyone selling a score
that separates them from these counts is selling the separation,
not measuring it.

### Extreme B — the interrogation misuse

Synthetic scenario: an investigator feeds a suspect's statement
through a pronoun counter, sees low first-person singular share,
and treats it as a deception flag in the interview room. The
suspect is a second-language speaker whose first language drops
subject pronouns, describing events that happened to other
people, frightened, regulating. Every moderator in Hauch et al.
points the wrong way, and the flag still lands on a real person
in a room with power asymmetry. This is why the lab outputs
counts with competing explanations and refuses the flag: the
misuse does not require malice, only a number and a deadline.

### Extreme C — the credibility-laundering misuse

Synthetic scenario: a platform computes "distancing index" over
user posts and quietly down-ranks accounts above a threshold.
Fiction writers, journalists, historians, trauma survivors
writing in third person to cope, and speakers of pro-drop
languages are systematically penalized; fluent first-person
fabricators are promoted. Fragmented can be truthful and
polished can fabricate — at scale, the index inverts its own
claim. No credibility score under any name includes this name.

### Extreme D — the verb-abstraction smear

Synthetic pair describing one invented event:

> Descriptive: "He struck the table and left."
> State: "He hates her. He is dangerous."

The second version's state verbs and adjectives invite trait
inference the first does not. Misuse runs both directions: an
accuser upgrades descriptive verbs to state verbs to manufacture
character; a defender downgrades state claims to descriptive
verbs to manufacture innocence. Where the upgraded verbs are in the layer's lists ("He believed
she knew" counts state verbs), the layer counts abstraction so a
reader can see the upgrade happen; where they are not ("hates",
"dangerous" above — adjectives are not coded), the upgrade is
invisible to the layer and the count stays zero. Either way it
does not decide which version is true.

### Extreme E — the self-profile trap

Synthetic scenario: a person runs their own journal through the
layer, sees first-person share drop across a hard month, and
reads it as proof of dissociation or deterioration. The drop is
equally consistent with writing about other people more, coping
better, genre shift to fiction, or an audience change. Self-
surveillance with uncalibrated counts manufactures pathology
from positioning. Crisis gets human support (US: 988; immediate
danger: 911), not classification — including self-classification.

## 5. Guardrails, mechanically

- Counts and shares only; no distancing score, index, or flag
  exists in code, and tests pin its absence.
- Directive genre not assessed; headings/directives excluded.
- Inferred field lists competing explanations ordinary-first,
  including fictional framing and emotion regulation, and
  selects none.
- Unknown field states deception/trauma/diagnosis/sincerity/
  credibility are not estimated.
- Within-person, comparable genre/audience comparison is the
  minimum condition for a shift to mean anything; cross-person
  ranking is misuse, per Extreme C.
- Python and JS engines are parity-tested on the same fixtures;
  a distribution that differs by implementation would be an
  artifact, and artifacts must not become findings.

## 6. Limitations

Verb lists are small and English-only; pronoun classes miss
names, titles, and zero-pronoun constructions; "her" is counted
third-person whether object or possessive; abstraction mapping
is heuristic and unvalidated against human LCM coding; no
calibration exists for any aggregate here, and none is claimed.
Pronoun patterns do not travel unchanged across languages.
Shares here are of pronouns, not of words as in LIWC-style
research rates: impersonal "it"/"one" inflate the denominator, so
a share can move with zero change in first-person rate. "One" is
counted impersonal even as a numeral, and case-folding counts
"US"/"IT" acronyms as pronouns; both are disclosed false
positives. Action-verb category counts double-count verbs in two
categories (entered/left: physical_action and movement), so
their sum exceeds verb tokens; abstraction counts each verb once.
Genre gate is primary-genre only: directive prose inside a
narrative-primary document is counted, and a misclassified
directive document is assessed.
