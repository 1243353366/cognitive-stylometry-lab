# Data dictionary

## Files

| Path | Contents |
| --- | --- |
| `data/raw/<document_id>.txt` | Original text, UTF-8, never overwritten. |
| `data/processed/<document_id>.txt` | Normalized copy (NFC, whitespace collapsed). Changes recorded in metadata. |
| `data/annotated/<document_id>.json` | Per-segment annotations (see `schemas/annotation.schema.json`). |
| `data/metadata/<document_id>.json` | Provenance record: IDs, type, genre, language, source category, SHA-256, normalization changes, segment count. |
| `data/manifest.json` | Ingestion manifest: one entry per document (see `schemas/document.schema.json`). |

## Metadata fields

| Field | Meaning |
| --- | --- |
| document_id | Unique document ID. |
| participant_id | Pseudonymous participant ID. Never a real name. |
| event_id | Source event ID, when the document describes a documented event. |
| document_type | baseline, first_account, retelling, transformation, other. |
| genre | Genre, e.g. diary entry, interview answer, message. |
| language | Language code, e.g. en. |
| source_category | Claimed source: firsthand, hearsay, inference, mixed, unknown. Not a truth judgment. |
| raw_path / processed_path | File locations. |
| sha256 | SHA-256 of the raw file. Used to detect overwrites. |
| normalization_changes | What normalization changed, in words. |
| segment_count | Number of segments in the processed text. |

## Database tables

See `database/schema.sql`: participants, events, documents,
versions, segments, annotations, analysis_runs, codebook,
audit_log. The database records provenance; the files are the
corpus.
