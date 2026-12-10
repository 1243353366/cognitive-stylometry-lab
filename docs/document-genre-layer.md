# Layer 0: document genre

> **Status:** implemented in `corpus/scripts/document_genre.py` (Python) and
> `worker/src/engine.js` (JavaScript, parity-tested). Rule-based, uncalibrated,
> and it does not renumber the seven stacked-profile layers — it runs *before*
> them and decides which of them apply.

## The problem this exists to fix

A parser that applies one evidentiary frame to every text produces artifacts
that describe the parser, not the writer. The clearest case is a policy
document:

```text
* revoke credentials
* preserve evidence
* notify stakeholders
```

An annotator that looks for subject-verb-object finds no subject, records
`agency: unspecified`, and a downstream counter reports *"segments with blurred
or unclear agency: 140 of 143."* That number is arithmetically correct and
interpretively worthless. The actor is omitted because the instruction is what
matters, not who carries it out.

The same failure shows up in source attribution. Every segment in a policy
document gets *"no source claim was observed"*, which is true and useless: a
guidance document is not trying to establish provenance. "How do you know?" is
the central question for a witness statement and an irrelevant one for
"Rotate credentials after exposure."

The questions differ by genre. So the genre has to be decided first.

## What layer 0 does

Reads **surface form only** and scores eight genres:

| Genre | Family | What it looks like |
| --- | --- | --- |
| narrative | account | past-tense first person, sequence markers |
| testimony | account | the same, plus reported speech |
| policy | directive | deontic modals, abstract nouns, imperatives |
| procedure | directive | numbered or bulleted steps, imperatives, sequence |
| instruction | directive | imperatives plus second person |
| argument | exposition | causal connectives, claims and support |
| research | exposition | citation markers, method vocabulary |
| reflection | reflection | first person plus reflection phrases, few events |

Surface signals counted: lines, bullet lines, heading lines, imperative lines,
question lines, word tokens, and per-100-word ratios for first person, second
person, deontic modals, past-tense first person, perception verbs, sequence
markers, reported speech, argument connectives, research vocabulary, abstract
nouns, and reflection phrases.

Output per text:

```json
{
  "primary": "reflection",
  "confidence": "moderate",
  "mixed": true,
  "scores": [{"genre": "procedure", "score": 0.66}, "..."],
  "signals": {"lines": 19, "bullet_lines": 9, "imperative_lines": 10, "...": 0},
  "blocks": [{"index": 0, "primary": "reflection", "word_tokens": 51}],
  "gates": {"source_provenance": "applied", "agency_omission": "applied",
            "imperative_action": "applied"},
  "notes": ["..."]
}
```

Scores run through a saturating curve, `raw / (raw + 1.5)`, rather than a hard
clamp, so no genre pins at 1.00 and the margins between genres stay meaningful.
Confidence needs a real margin over the best genre in a *different* family, plus
at least 150 words for "high".

## The gates

This is the part that changes behaviour:

| Primary family | source provenance | agency omission | imperative action |
| --- | --- | --- | --- |
| account (narrative, testimony) | applied | applied | applied |
| reflection | applied | applied | applied |
| exposition (argument, research) | applied | applied | applied |
| directive (policy, procedure, instruction) | **suppressed** | **suppressed** | applied |

A suppressed reading is not silently dropped. The counters report the segments
as their own pattern instead:

> **Segments stated as directives (imperative, actor omitted by convention)**
>
> * Ordinary cause: directives name the action and leave the actor implicit —
>   "rotate credentials" addresses whoever is running the procedure. The
>   omission is the form working as intended.
> * Not applicable here: an omitted actor in an imperative is a grammatical
>   convention of policy and procedural writing, not a narrative feature, so
>   this pattern is not read as trauma-consistent.
> * Not applicable here: the same convention means it is not read as evidence
>   of strategic distancing either.

## Mixed documents

Most real submissions are mixed. A single whole-text score is an average, and
an average of two genres describes neither, so layer 0 also reads **blocks**:
paragraph runs separated by blank lines, at least 20 word tokens each.

`mixed` is true when the blocks span more than one family. When that happens:

1. The document-level **primary** becomes the genre that covers *most of the
   text by words*, not the one with the densest surface cues. A reflection plus
   a policy annex reports as reflection, because that is most of the document.
2. **No document-level gate is applied.** The parts disagree, so the document
   cannot be read under one frame.
3. **Per-segment gating still applies.** Every imperative segment is gated
   individually, whichever document it sits in.
4. Confidence is capped at moderate. Two genres present is not a high-confidence
   single-genre reading, whatever the numbers say.

Worked example, reflection (140 words) plus a credential-response policy (123
words), same 27 segments both times:

| Counter | Before layer 0 | After |
| --- | --- | --- |
| source uncertainty | 27 of 27 | 12 of 27 |
| blurred agency | 21 of 27 | 6 of 27 |
| short, fragmented | 9 | 0 |
| directives | not counted | 11 |
| headings | not counted | 4 |

Before layer 0 the tool reported that *every* segment failed to state a source
and that 21 of 27 had unclear agency. After it, the 11 directives and 4 headings
are reported as what they are, and the remaining 12 source readings are the
reflection sentences — which is correct, because a reflection does make claims
about the world, and where it does, provenance applies.

## Structure, not just genre

Two structural readings ride along, because they cause the same distortion:

* **Headings.** `## Scope` is not a sentence. It has no actor and makes no
  claim, so it is annotated `structure: heading` and excluded from the agency,
  source, and fragmentation counters.
* **Imperatives.** `Revoke credentials.` is the most direct statement of action
  a text can make. Annotated `clause_mood: imperative` plus
  `directive_verb: revoke`, and the action-structure section now says so
  instead of reporting "no action verb observed."

Both are emitted as their own annotation layers, so the gates use them without
re-parsing text.

## What this cannot do

* **It is not a validated classifier.** The weights were chosen by reading
  documents, not fitted to a labelled corpus. Nothing here is calibrated, and
  no accuracy figure is claimed for it. The only calibrated number in this
  project is source attribution (0.650 on synthetic samples, see
  `docs/calibration-pass-2.md`), and it does not apply to genre.
* **Narrative and testimony are nearly the same surface form.** They are
  separated only by reported speech and sequence markers, and the two are
  expected to be confused on short or dialogue-heavy text. They share a family,
  so the gates are identical and the confusion costs nothing operationally.
* **Directive detection is a lexicon.** A base-form verb list plus a small
  guard list ("use of force" is a noun phrase; "you must rotate" names its
  actor). Verbs outside the list are missed, and a noun that happens to sit in
  the list at the head of a line can be misread.
* **Headings are guessed from shape.** Markdown markers, all-caps lines, and
  short title-case lines. A title-cased sentence fragment will be read as a
  heading.
* **English only.** Every list and pattern is English, and the ASCII-explicit
  regexes are there for JavaScript parity, not for multilingual robustness.
* **A genre label is not a claim about the writer.** It says what kind of text
  this looks like, so the right questions get asked. A misclassification
  changes which questions are asked, not what is true.

## Naming, and two things called genre

Three different things in this project could be called "genre":

| Name | Where | Means |
| --- | --- | --- |
| `document_type` | corpus metadata | a document's role in the corpus: baseline, first_account, retelling, transformation |
| `genre` | corpus metadata | human-assigned source form: diary entry, interview answer, message |
| `document_genre` | ingested record, explainer output | **this layer** — a rule-based rhetorical read of the text |

The computed one is deliberately not called `document_type`, because that name
is already taken by something else and conflating the two would be a quiet bug.

## Running it

```sh
python3 -c "from corpus.scripts.document_genre import classify_genre; \
import json; print(json.dumps(classify_genre(open('sample.txt').read()), indent=2))"
```

```sh
python3 -m screenshot.ingest --input record.json --out ingested.json
python3 -m screenshot.explain --input ingested.json   # includes the layer-0 block
```

Tests: `corpus/test_document_genre.py` (23), `screenshot/test_genre_gating.py`
(21), `worker/test/genre.test.mjs` (11), plus parity in
`worker/test/parity.test.mjs` — the JavaScript port must produce output
identical to Python's on every fixture, including the floating-point scores.
