# Research corpus and relational database

> Build two connected systems: a research corpus that preserves the
> original language data, and a relational database that records its
> provenance, annotations, and analysis.

Don't start by collecting thousands of allegations. Start with a
small, carefully controlled corpus where you know how each text was
produced. Otherwise, you won't know whether a linguistic pattern
reflects the original speaker, a translator, a reteller, an editor,
or the platform.

The unit of analysis is the individual account or text segment,
linked to its source event and any later retellings — not simply a
person or an allegation.

## 1. Define the corpus before building the database

Four initial collections:

* **Baseline corpus:** ordinary, non-allegation writing from consenting participants.
* **First-account corpus:** participants' initial descriptions of a controlled or documented event.
* **Retelling corpus:** later accounts of the same event, with the transmission history recorded.
* **Transformation corpus:** translated, edited, or paraphrased versions, with the transformation process documented.

This lets you compare ordinary language against allegation language
without assuming that unusual writing indicates deception.

## 2. Database architecture

PostgreSQL for the main database and ordinary UTF-8 text files for
the corpus itself.

Keep the text separate from the metadata. This makes the corpus
easier to version, validate, and migrate.

Suggested database structure:

* **participants** — pseudonymous participant ID, consent scope, language, broad study cohort
* **documents** — document ID, participant ID, document type, date, genre, language, source category
* **versions** — original, translation, paraphrase, revision
* **segments** — sentence and paragraph boundaries
* **annotations** — verbs, agency, tense, source claims
* **analysis_runs** — feature extraction, model versions, results
* **codebook** and **audit_log** — annotation definitions, annotator decisions, corrections, provenance of changes

### Recommended tables

| Table | Important fields |
| ------------- | --------------------------------------------------------------- |
| participants | participant_id, consent_status, cohort |
| documents | document_id, participant_id, genre, language |
| events | event_id, event_type, event_date_precision |
| versions | version_id, document_id, parent_version_id, transformation_type |
| segments | segment_id, version_id, sequence_number, text |
| annotations | segment_id, category, value, annotator_id, confidence |
| analysis_runs | run_id, tool_version, model_version, timestamp |
| codebook | category, definition, inclusion_rules, exclusion_rules |
| audit_log | record_id, change_type, reason, timestamp |

One important design choice: keep participant identity information
in a separate, access-restricted system. Pseudonymization does not
guarantee anonymity.

The actual schema is in [`corpus/database/schema.sql`](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/corpus/database/schema.sql), and the
ingestion pipeline in [`corpus/scripts/`](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/corpus/scripts/ingest.py).

## 3. Design the annotation system

This is where the stylometry and verb research connect.

Use separate annotation layers rather than trying to label
everything with one classifier.

| Annotation layer | Example labels |
| ------------------- | ----------------------------------------------------------------- |
| Part of speech | VERB, NOUN, ADJ |
| Verb semantics | Physical action, perception, cognition, communication |
| Agency | Actor, experiencer, recipient, unspecified |
| Tense/aspect | Past, present, future, completed, ongoing |
| Modality | Certain, possible, intended, hypothetical |
| Source attribution | Firsthand claimed, hearsay claimed, inference, unknown |
| Evidential status | Independently corroborated, uncorroborated, disputed, unavailable |
| Narrative structure | Event, interpretation, evaluation, consequence |
| Stylometry | Function-word frequency, syntax, lexical diversity |
| Transformation | Translation, editing, paraphrase, retelling |

Keep source attribution separate from evidentiary status.

For example, "I saw him leave" is a firsthand-source claim. It is
not automatically independently corroborated.

Also, avoid assigning emotional states or diagnoses to individual
texts as ground truth. If you study emotion, use explicitly
defined, contextually grounded annotations and record uncertainty.

## 4. File organization

A manageable project directory:

```text
allegation-linguistics/
│
├── README.md
├── LICENSE
├── CODEBOOK.md
├── DATA_DICTIONARY.md
├── data/
│   ├── raw/
│   ├── processed/
│   ├── annotated/
│   └── metadata/
│
├── schemas/
│   ├── document.schema.json
│   └── annotation.schema.json
│
├── database/
│   └── schema.sql
│
├── scripts/
│   ├── ingest.py
│   ├── normalize.py
│   ├── annotate.py
│   └── validate.py
│
├── analysis/
│   ├── stylometry/
│   ├── verbs/
│   ├── source_monitoring/
│   └── transformations/
│
└── reports/
```

Never overwrite original text. Keep a separate processed copy, and
record every transformation.

The LADAL corpus-compilation tutorial provides a practical workflow
for cleaning, organizing, annotating, and validating corpus data.
(Link as supplied: <https://ladal.edu.au/tutorials/repro/repro.html> —
checked 2026-12-07, it redirects to
<https://ladal.edu.au/tutorials/reproducibility/reproducibility.html>.)

## 5. Recommended technology

* **PostgreSQL** — main relational database. Handles relationships between documents, versions, participants, and annotations. [Official website](https://www.postgresql.org/)
* **Python** — ingestion, preprocessing, feature extraction, and validation. [Official website](https://www.python.org/)
* **spaCy** — tokenization, part-of-speech tagging, dependency parsing, and linguistic feature extraction. [Documentation](https://spacy.io/)
* **TEI** — standardized representation of texts, annotations, and editorial decisions. [Documentation](https://tei-c.org/)
* **Git** — version control for code, schemas, annotation guidelines, and non-sensitive research documentation. Don't put identifiable raw participant text in an ordinary Git repository. [Official website](https://git-scm.com/)

Note on this repo's implementation: the pipeline in `corpus/scripts/`
is standard-library only, so it runs without installing anything.
spaCy is planned, not yet wired in — `annotate.py` is rule-based
only, and there is no part-of-speech tagging in the implementation
yet despite spaCy being listed here as the tool for it. (An earlier
draft of this doc claimed spaCy was used when available; that was
wrong, and it was corrected after review.) TEI is likewise listed as
a recommended technology but no TEI output exists yet. The
rule-based annotator is a demo, not a validated analysis: it matches
verb lists and surface patterns, and its output is labelled as such.
It emits 8 of the 10 layers — verb semantics, agency, tense/aspect,
modality, source attribution, part of speech (heuristic only),
stylometry (computed type-token ratio and function-word share), and
evidential status (always "unavailable"). Narrative structure needs
human annotation and transformation is version-level data, so
neither is emitted by the segment annotator.

## 6. How to build the first corpus

Start with a pilot of approximately 100–200 controlled or consented
text samples, rather than aiming for a huge dataset immediately.

| Collection | Pilot target |
| ----------------------------- | ------------ |
| Neutral baseline writing | 30 |
| Initial event accounts | 30 |
| Retellings | 30 |
| Translated or edited versions | 30 |
| Total | 120 |

These are planning targets, not statistical power calculations. Use
multiple samples per participant where possible, with
participant-level separation in evaluation so the same person's
writing doesn't leak across training and test sets.

For sensitive allegations, threats, and suicidal communication, use
an approved research protocol, appropriate human-subjects oversight,
strict access controls, and a clear intervention procedure. Don't
assemble identifiable allegations about real people from social
accounts or use the corpus to covertly identify or rank vulnerable
individuals. NIH provides guidance on controlled access for
sensitive participant-level research data. (As supplied; not
independently verified here.)

## 7. Quality assurance

Before trusting the results:

* Have at least two independent annotators label a subset.
* Measure agreement using Cohen's kappa or Krippendorff's alpha, as appropriate.
* Record disagreements rather than silently resolving them.
* Keep a decision log.
* Test whether results survive changes in sampling, tokenization, and annotation rules.
* Keep participant-level train/test separation.
* Preserve the original source and every transformation.

See the corpus reproducibility guidance here: [LADAL: Reproducible Research](https://ladal.edu.au/tutorials/reproducibility/reproducibility.html) (the supplied link redirects here; checked 2026-12-07).

## Recommended build order

1. Write the research questions and corpus inclusion criteria.
2. Define the annotation codebook.
3. Create the PostgreSQL schema.
4. Build a small consented pilot corpus.
5. Implement text ingestion and version tracking.
6. Add spaCy-based linguistic annotation.
7. Manually validate verb, agency, and source-monitoring labels.
8. Establish reliability and baseline measurements.
9. Only then develop statistical models.

One architectural decision to make early: keep the stylometric
baseline, allegation content, and source-provenance annotations as
separate data layers. You can join them during analysis, but don't
let one layer silently determine another.

That separation will make the research more defensible and make it
much easier to discover when a supposed linguistic pattern is
actually a translation, editing, or context effect.

## Status

Proposed, not validated. The schema and pipeline in `corpus/` are a
working implementation of this design, tested locally with synthetic
sample data — not a deployed database, and not a validated analysis.
No real participant data is in this repo; the sample texts are
invented controlled-event accounts.
