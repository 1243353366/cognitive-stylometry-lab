# Annotation codebook

Definitions for every annotation layer in the corpus. Annotators
label what the text *claims*, not what is true. Source attribution
and evidential status are separate layers: a firsthand-source claim
is not automatically independently corroborated.

## Verb semantics

| Value | Definition | Inclusion | Exclusion |
| --- | --- | --- | --- |
| physical_action | Reported observable bodily conduct | grabbed, struck, followed, took | Verbs of speech or thought |
| communication | Speech acts and communication | said, texted, threatened, told | Silent actions |
| mental_state | Claims about internal states | believed, knew, suspected, thought | Observable conduct |
| causation | Attribution of responsibility | caused, forced, prevented, allowed | Mere sequence |
| movement | Change of place | entered, left, approached | Staying put |
| intentionality | Intent asserted or inferred | planned, intended, attempted | Completed actions with no intent claim |
| perception | Claims of firsthand sensory access | saw, heard, noticed, felt | "Heard that" (see epistemic) |
| epistemic | Claimed source of knowledge | learned, discovered, heard that | Direct perception |

A verb can sit in more than one category by design. Classify by
function in context, not by word form alone.

## Verb abstraction

Heuristic mapping of verb-semantics categories onto Semin &
Fiedler's linguistic category model levels: descriptive_action
(physical_action, movement), interpretive_action (communication,
causation, intentionality), state (mental_state, perception,
epistemic). Not validated LCM coding; adjectives not coded.

## Pronoun reference

Each pronoun token by class: first_person_singular,
first_person_plural, second_person, third_person, impersonal.
Observed textual positioning only — never a deception, trauma,
diagnosis, or credibility reading. See
docs/stylometry-action-pronouns.md.

## Agency

| Value | Definition |
| --- | --- |
| actor | The grammatical actor of the action |
| experiencer | The one who experiences or receives it |
| recipient | The one the action is directed at |
| unspecified | No actor is named |

## Tense / aspect

Past, present, future, completed, ongoing, unspecified.

## Modality

| Value | Definition |
| --- | --- |
| certain | No qualification: definitely, certainly, clearly |
| possible | Probably, maybe, might, could |
| intended | Intended, planned, meant to, deliberately |
| hypothetical | If, would, suppose |

"Deliberately" is intent, not certainty: it belongs here, under
intended, not under certain. An earlier draft put it under certain;
that conflated intentionality with epistemic modality.

## Source attribution

| Value | Definition |
| --- | --- |
| firsthand claimed | The writer claims direct perception ("I saw") |
| hearsay claimed | The writer claims someone else said it ("told me", "heard that") |
| inference | The writer claims a conclusion ("I thought", "probably") |
| unknown | No source is stated |

## Evidential status

Independently corroborated, uncorroborated, disputed, unavailable.
This is never inferred from the wording alone. The rule-based demo
annotator always emits "unavailable" for this layer.

## Narrative structure

Event, interpretation, evaluation, consequence.

## Stylometry

Function-word frequency, syntax, lexical diversity. Computed from
the text, never assigned by hand.

## Transformation

Translation, editing, paraphrase, retelling. Records how a version
relates to its parent version.

## What is never annotated as ground truth

Emotional states and diagnoses. If emotion is studied, use
explicitly defined, contextually grounded annotations and record
uncertainty.
