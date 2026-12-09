# Corpus and database

Two connected systems: a research corpus that preserves the
original language data (UTF-8 text files under `data/`), and a
relational database that records its provenance, annotations, and
analysis (`database/schema.sql`, PostgreSQL).

Design doc: [`docs/corpus-and-database.md`](https://github.com/1243353366/cognitive-stylometry-lab/blob/main/docs/corpus-and-database.md).

## Layout

- `database/schema.sql` — PostgreSQL schema (10 tables). Apply with `psql -d allegation_linguistics -f corpus/database/schema.sql`.
- `scripts/ingest.py` — ingestion: raw copy (never overwritten), normalized processed copy, segments, rule-based annotations, metadata.
- `scripts/normalize.py` — NFC + whitespace normalization, with a recorded list of changes.
- `scripts/annotate.py` — rule-based demo annotator (verb semantics, agency, modality, tense/aspect, source attribution, part of speech, stylometry, evidential status). Every annotation is marked `rule-based-demo`, confidence `low`. spaCy is planned, not yet wired in — there is no POS tagging beyond a word-list heuristic yet. Narrative structure and transformation are not emitted by the segment annotator (human annotation and version-level data respectively).
- `scripts/validate.py` — manifest, SHA-256, processed-vs-raw, and annotation-category checks.
- `schemas/` — JSON schemas for manifest entries and annotations.
- `CODEBOOK.md` / `DATA_DICTIONARY.md` — annotation definitions and file/field meanings.
- `data/` — sample manifest and three synthetic sample texts (invented controlled-event accounts, not real participant data).

## Run it

```bash
python3 -m unittest discover -s corpus -v
python3 -m corpus.scripts.ingest --manifest corpus/data/manifest.json --corpus-dir corpus
python3 -m corpus.scripts.validate --corpus-dir corpus
```

## Rules

- Never overwrite original text. Keep a separate processed copy and record every transformation.
- Participant identity information lives in a separate, access-restricted system. Pseudonymization does not guarantee anonymity.
- Don't put identifiable raw participant text in an ordinary Git repository.
- Source attribution and evidential status are separate layers. A firsthand-source claim is not automatically independently corroborated.
- Never annotate emotional states or diagnoses as ground truth.
