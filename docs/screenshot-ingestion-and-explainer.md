# Screenshot ingestion and the plain-language explainer

## The central principle

> Help people understand what was said, what is known, what is inferred, and what remains unknown.

That is the organizing idea of this project. Every output sorts into
four buckets — **said / known / inferred / unknown** — and the layers
exist to serve those buckets, not the other way round.

## Who this is for

Five ordinary use cases, not niche intelligence problems:

1. **Someone receives an alarming allegation** and needs to separate
   firsthand information from hearsay.
2. **Someone is trying to understand how a rumor changed as it
   spread** — what the first account said, and what changed in each
   retelling.
3. **Someone receives a threatening message** and needs to preserve
   its context without jumping to conclusions.
4. **Someone is supporting a person in crisis** and needs to
   distinguish what that person explicitly communicated from what an
   observer inferred. The message says "I can't do this anymore" —
   that is what was said. That the person intends to harm themselves
   is an inference, and a dangerous one to treat as known. The
   crisis-support use is covered in depth in
   [docs/harm-communication.md](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/harm-communication.md),
   which is the reader-side support tool for this situation: a tool
   for someone reading a concerning message, not a bulk system for
   identifying people. This module builds on it — it ingests the
   screenshot, sums it up, and explains the seven sections below — it does not
   duplicate or contradict it.
5. **Someone is trying to understand why two people remember the
   same event differently.** One says "I saw him take the phone";
   the other says "Someone told me he took it." Those are different
   kinds of claims — firsthand vs. hearsay — and the difference is
   visible in the wording itself, before anyone asks who is right.

## What this will never do

A hard guardrail, on the same level as no diagnosis, no verdict, and
no credibility assignment: this tool must never produce a credibility
score, a lie / danger / mental-illness / trustworthiness
classification, or anything that functions as one of those under
another name. That would undermine its strongest contribution.

A person with fragmented writing might be telling the truth. A
polished person might be fabricating. Someone experiencing suicidal
thoughts needs human support, not a linguistic classification. The
tool should improve the quality of human judgment, not replace it.

The distinction matters: this shouldn't become an automated
credibility score. It should make the evidence easier to understand.
If a planned feature would cross that line, it is left out.

## Two audiences

The public-facing version is built around communication clarity and
evidence provenance, with the more technical stylometry research
underneath it:

- **Ordinary people** who need help understanding complicated
  communications. They see the summary and the seven sections below: what is
  established, what is reported, and what is still uncertain. They
  do not see a 40-feature linguistic profile.
- **Researchers and forensic linguists** who need rigorous
  methodology. They get the layers, the corpus and database, the
  annotator's full feature set, and the Further Reading — the
  technical work underneath the public surface.

Making careful reasoning accessible without pretending that human
behavior can be reduced to a score — that is the practical
opportunity here.

## Screenshot ingestion

`python3 -m screenshot.ingest --input record.json --out ingested.json`

The caller supplies a screenshot **record** — a JSON object
describing a screenshot and, crucially, a transcription of what it
shows. The module records what was supplied and what was missing,
computes a SHA-256 of the image file when one is given, assigns a
best-evidence tier, and runs the supplied transcription through the
corpus annotator (verb semantics, source attribution, evidential
status).

### What it does not do

- **No OCR.** There is no image reading here at all. The
  transcription is exactly what the caller typed, labelled "as
  supplied by the caller". If the transcription is wrong, the
  analysis is wrong in the same way, and nothing in the output will
  catch that. OCR is out of scope for this pass; adding it would
  need its own accuracy testing before any transcription could be
  presented as read rather than supplied.
- **No authenticity claim.** A tier 3 record is not a verified
  original; it is a record in which the caller says the original is
  available, metadata is present, the image is not cropped, and full
  context was supplied. The tool cannot check any of that.
- **No credibility judgment.** Evidential status is always
  "unavailable": a firsthand claim in the text is a claim, not a
  corroborated fact.

### Best-evidence tiers

The tiers mirror Causation's intake module (tiers 0–3, same
meanings), so a record can move between the two projects without its
tier changing meaning. Tiers describe the *record*, never
admissibility.

| Tier | Meaning |
| --- | --- |
| 0 | No usable screenshot record — no text and no file hash. |
| 1 | Screenshot only — no original, cropped, no metadata, or excerpt. |
| 2 | Screenshot plus an available original, or full context with a source. |
| 3 | Original available, metadata present, not cropped, full context. |

Even tier 3 is only "best evidence satisfied as far as this tool can
assess" — a court decides admissibility. Hearsay and completeness
flags are flags to review, not findings.

### Record fields

Required: `screenshot_id`, `transcription`. Recommended:
`supplied_by`, `supplied_at`, `source_claim`, `image_path`,
`file_hash`, `source_url`, `has_metadata`, `is_cropped`,
`original_available`, `full_context`, `event_id` (so comparisons
can warn when two records are about different events). Missing fields are reported in
the output, never silently filled in — and a blank field counts as
missing, not supplied. If an `image_path` is given and the file
cannot be found, that is reported too. If a supplied `file_hash`
does not match the computed hash of the image file, that is reported
as well, and the computed hash is kept. A hash that was only supplied
by the caller is labelled as supplied, not as computed — the output
distinguishes "computed from the image file" from "as supplied by
the caller, not checked against a file".

Field aliases from Causation's intake module are accepted, so a
record can genuinely move between the two projects: `text` or
`transcribed_text` for the transcription, `sha256` for the file
hash. The tier meanings already matched; the field names now do too.

## Minimum sample: 200 words

The method is meant for more than a couple of sentences. A sample
under **200 words** does not run. Ingestion, the explainer, and
comparison all fail with the same message:

> we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger.

Word counting is defined once and used everywhere (Python and the
landing page): whitespace-separated tokens that contain at least one
letter or digit. Hyphenated words count as one, numbers count, and
punctuation-only tokens do not. Unspaced scripts (Chinese,
Japanese) count as one token per unbroken run, so the minimum is
effectively unreachable for unspaced prose — a known limit of a
whitespace definition, stated rather than hidden. On the landing
page, typed text and
uploaded text files (`.txt`, `.md`) are counted locally in the
browser; PDFs and screenshots cannot be word-counted on the page,
so it says so and asks for pasted text or a text file. Analysis
runs in the browser; the text is never sent anywhere and nothing
is stored — the copy-paste export is the only copy. (An optional
server deployment exists in `worker/`; it is not deployed.)

The library functions take an explicit `enforce_minimum=False`
opt-out for unit tests and research fixtures with deliberately short
synthetic samples. The CLIs and the page always enforce. The corpus
pipeline is a separate research entry point and does not apply this
gate; its pilot documents are governed by the corpus codebook.

## The plain-language explainer

`python3 -m screenshot.explain --input ingested.json`

The explainer takes an ingested record, sums the whole thing up in
plain words, and explains it for a non-technical reader. The summary
comes first, sorted by the central principle — **what was said**
(the transcription, verbatim), **what is known** (facts about the
record itself: what was supplied, the best-evidence tier, the hash —
never facts about the event described), **what is inferred**
(readings of the wording, labelled inferred and low-confidence), and
**what remains unknown**. The summary sits alongside the seven
sections below, not replacing them. It is rule-based and
template-driven like the rest of the explainer — standard library
only, not a language model and not AI — and it adds no new knowledge.

Before the seven sections, the explainer prints a **layer-0 document genre**
read: what kind of writing this is, how confident that reading is, whether the
document is mixed, and which readings were therefore applied. A policy or
procedural document suppresses the agency-omission and source-attribution
readings, because an omitted actor in "revoke credentials" is the convention of
the form. Directive segments are still reported, as directives. See
[docs/document-genre-layer.md](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/document-genre-layer.md).

The seven sections:

| Section | What a person sees |
| --- | --- |
| Original statement | What was actually written |
| Action structure | Who reportedly did what |
| Information source | Firsthand, hearsay, inference, unknown |
| Evidence | What independently supports or disputes a claim |
| Narrative changes | What changed between accounts |
| Uncertainty | What cannot responsibly be concluded |
| Next steps | What information or human support is needed |

Underneath the seven sections sits the organizing principle — what
was said, what is known, what is inferred, what remains unknown —
which the sections map onto: the original statement is what was
said; action structure, information source, and evidence are what is
known; narrative changes are known differences between accounts,
with any reading of *why* they changed kept as inference, never
upgraded; uncertainty is what remains unknown; next steps are what
would turn an unknown into a known.

The explainer surfaces three of the annotator's eight layers: verb
semantics, agency, and source attribution, plus modality in the
action structure and in comparisons. Tense/aspect, part of speech,
and stylometry are computed by the annotator but not shown in the
public output — they stay researcher-facing, with the corpus and
database, rather than in front of ordinary users. The verb and
source labels the public does see are rule-based demo labels at low
confidence, and the Evidence section says so.

Two sections need honest reading:

- **Evidence** will usually say that nothing in the record
  independently supports or disputes the claims in the text. That is
  the correct answer for a single screenshot. Evidential status is
  "unavailable" for every segment until independent evidence is
  supplied; the section does not invent support.
- **Narrative changes** with a single record says so: only one
  account was supplied, so no changes can be shown. To compare
  accounts, run the comparison:
  `python3 -m screenshot.explain --input first.json --compare second.json`
  Segments are aligned in order and differences in source claim,
  modality, and verbs are reported as observed differences — never
  as evidence of deception, and never as a credibility judgment.
  Unmatched segments are listed, not dropped: a detail present in
  the first account but not the second, or added in the second, is
  shown as such — added and omitted details are exactly what changed.
  If both records carry an `event_id` and they differ, the output
  warns that the comparison may be meaningless; only compare accounts
  of the same event.

The wording-readings in Action structure and Information source are
labelled as inferred, not established: they describe how the account
is constructed and how information is presented, not established
facts about the writer or proof of where information came from.

Every output states the limits: it does not decide what is true, it
does not diagnose anyone, and it does not assign credibility. It also
states the guardrail: it will never produce a credibility score or
classify someone as lying, dangerous, mentally ill, or trustworthy.

The explainer is **rule-based and template-driven** — standard
library only, no language model. It can only restate what the
annotator found and what the record says; it cannot add new
knowledge. Calling it "AI" would overstate it. A model-backed
explainer would be a different component, and would need its own
honesty checks — chiefly, that it never upgrades an inference to a
known — before it could be trusted with these sections.

## Worked example

This example is deliberately short to show the mechanics in two
sentences; as a real submission it is under the 200-word minimum
and the CLIs would reject it. The same tension applies to the
single-message use cases above — one threatening or crisis message
is under the minimum and does not run. That is the rule as set: the
method is meant for more than a couple of sentences, and short
material needs a bigger sample around it, not an exception.

Record (transcription as supplied by the caller):

> "I saw him take the phone from the table. Someone told me he took it."

Ingestion: tier 1 (screenshot only, cropped, no original, no hash),
2 segments. The first segment annotates as firsthand claimed
(perception: saw); the second as hearsay claimed (communication:
told). Evidential status "unavailable" for both.

The explainer renders the summary first (said: the two sentences;
known: tier 1, no hash, nothing independently supports or disputes;
inferred: across the segments, source claims observed include
firsthand claimed and hearsay claimed; unknown: transcription
accuracy, authenticity, truth), then the seven sections:

- **Original statement:** the two sentences, quoted verbatim.
- **Action structure:** the first segment's verbs are perception
  (saw), with experiencer / actor / recipient roles observed; the
  second's are communication (told) and physical action (took).
- **Information source:** first segment firsthand claimed, second
  hearsay claimed.
- **Evidence:** tier 1, no hash, and nothing in the record
  independently supports or disputes the claims.
- **Narrative changes:** only one account supplied, so none shown.
- **Uncertainty:** whether the transcription matches the screenshot
  (no OCR), whether the screenshot is genuine, whether the claims
  are true, and whether the original is preserved.
- **Next steps:** preserve the original, obtain the image file for
  its hash, check the transcription against the screenshot, ask the
  writer what they meant — and if someone is in distress, offer
  human support, not a linguistic reading, with 988 in the US (911
  if there is immediate danger) and a pointer to the harm doc's
  support-first response.

Comparison with a second record — the retelling "Someone told me he
took the phone." — reports the source claim changing from firsthand
claimed to hearsay claimed, labelled as an observed difference in how
the information is presented, not evidence that either version is
true or false.

## Status

Proposed and implemented as a demo, not validated. Tests pass
(`python3 -m unittest discover -s screenshot -v`). The tiers are
borrowed from Causation's tested intake module, but the explainer's
seven-section output has no user testing yet — whether a
non-technical reader actually understands the seven sections better
after reading an explanation is an open question, and the honest test
is to show it to one. The comparison only aligns segments in order;
it does not handle reordered, merged, or split retellings. It warns
when two records name different events, but it cannot check that
records without an `event_id` are about the same event — the caller
must ensure that.
