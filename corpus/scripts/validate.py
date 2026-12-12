"""Validation for the allegation-linguistics corpus.

Checks, without a database:
  - manifest entries match the document schema (required fields,
    allowed document_type / source_category values)
  - raw files exist and their SHA-256 matches the metadata record
  - processed files are the normalized form of the raw files
  - annotation values use only codebook categories
  - no raw file was overwritten with different content

Standard library only. Run from the repo root:
    python3 -m corpus.scripts.validate --corpus-dir corpus

The allowed values come from corpus/schemas/*.json, not from
hardcoded sets: the schemas are the authority, and this module
reads them. If a schema file is missing, the hardcoded fallback
sets below are used and a warning is printed.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from .normalize import normalize

_FALLBACK_DOCUMENT_TYPES = {"baseline", "first_account", "retelling", "transformation", "other"}
_FALLBACK_SOURCE_CATEGORIES = {"firsthand", "hearsay", "inference", "mixed", "unknown"}
_FALLBACK_ANNOTATION_CATEGORIES = {
    "verb_semantics", "verb_abstraction", "pronoun_reference",
    "agency", "tense_aspect", "modality",
    "source_attribution", "evidential_status", "narrative_structure",
    "stylometry", "transformation", "part_of_speech",
    "clause_mood", "directive_verb", "structure",
}
REQUIRED_FIELDS = {"document_id", "participant_id", "document_type", "source_path"}


def _load_schema_enums(corpus_dir: Path):
    """Read allowed values from the JSON schemas. Returns
    (document_types, source_categories, annotation_categories)."""
    schemas_dir = corpus_dir / "schemas"
    document_types = set(_FALLBACK_DOCUMENT_TYPES)
    source_categories = set(_FALLBACK_SOURCE_CATEGORIES)
    annotation_categories = set(_FALLBACK_ANNOTATION_CATEGORIES)
    try:
        doc_schema = json.loads((schemas_dir / "document.schema.json").read_text())
        document_types = set(doc_schema["properties"]["document_type"]["enum"])
        source_categories = set(doc_schema["properties"]["source_category"]["enum"])
    except (FileNotFoundError, KeyError, json.JSONDecodeError):
        print("warning: document.schema.json unreadable, using fallback enums", file=sys.stderr)
    try:
        ann_schema = json.loads((schemas_dir / "annotation.schema.json").read_text())
        annotation_categories = set(ann_schema["properties"]["category"]["enum"])
    except (FileNotFoundError, KeyError, json.JSONDecodeError):
        print("warning: annotation.schema.json unreadable, using fallback enums", file=sys.stderr)
    return document_types, source_categories, annotation_categories


def validate_manifest_entry(entry, document_types=None, source_categories=None):
    document_types = document_types or _FALLBACK_DOCUMENT_TYPES
    source_categories = source_categories or _FALLBACK_SOURCE_CATEGORIES
    errors = []
    missing = REQUIRED_FIELDS - set(entry)
    if missing:
        errors.append(f"missing fields: {sorted(missing)}")
    if entry.get("document_type") not in document_types:
        errors.append(f"bad document_type: {entry.get('document_type')!r}")
    if entry.get("source_category", "unknown") not in source_categories:
        errors.append(f"bad source_category: {entry.get('source_category')!r}")
    if "source_path" in entry and not Path(entry["source_path"]).exists():
        errors.append(f"source_path not found: {entry['source_path']}")
    return errors


def validate_corpus(corpus_dir: Path):
    """Return a list of error strings; empty means valid.

    Validates the manifest itself, then every ingested record, and
    checks that every manifest entry was actually ingested with its
    processed and annotated files present and consistent.
    """
    errors = []
    document_types, source_categories, annotation_categories = _load_schema_enums(corpus_dir)
    metadata_dir = corpus_dir / "data" / "metadata"
    annotated_dir = corpus_dir / "data" / "annotated"

    manifest_path = corpus_dir / "data" / "manifest.json"
    manifest_ids = set()
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest:
            manifest_ids.add(entry.get("document_id"))
            for error in validate_manifest_entry(entry, document_types, source_categories):
                errors.append(f"manifest {entry.get('document_id', '?')}: {error}")
    else:
        errors.append("no data/manifest.json found")

    if not metadata_dir.exists():
        errors.append("no data/metadata/ directory — nothing ingested yet")
        return errors

    ingested_ids = set()
    for metadata_path in sorted(metadata_dir.glob("*.json")):
        record = json.loads(metadata_path.read_text(encoding="utf-8"))
        doc_id = record.get("document_id", metadata_path.stem)
        ingested_ids.add(doc_id)

        # Paths in metadata are relative to the corpus directory.
        raw_path = corpus_dir / record["raw_path"]
        if not raw_path.exists():
            errors.append(f"{doc_id}: raw file missing: {raw_path}")
            continue
        digest = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        if digest != record.get("sha256"):
            errors.append(f"{doc_id}: raw file SHA-256 mismatch (was it overwritten?)")

        processed_path = corpus_dir / record["processed_path"]
        if not processed_path.exists():
            errors.append(f"{doc_id}: processed file missing: {processed_path}")
        else:
            normalized, _ = normalize(raw_path.read_text(encoding="utf-8"))
            if processed_path.read_text(encoding="utf-8") != normalized:
                errors.append(f"{doc_id}: processed file is not the normalized raw text")

        annotated_path = annotated_dir / f"{doc_id}.json"
        if not annotated_path.exists():
            errors.append(f"{doc_id}: annotated file missing: {annotated_path}")
        else:
            annotated = json.loads(annotated_path.read_text(encoding="utf-8"))
            if len(annotated) != record.get("segment_count"):
                errors.append(
                    f"{doc_id}: segment_count {record.get('segment_count')} "
                    f"does not match {len(annotated)} annotated segments"
                )
            for segment in annotated:
                for ann in segment.get("annotations", []):
                    if ann.get("category") not in annotation_categories:
                        errors.append(f"{doc_id}: unknown annotation category: {ann.get('category')!r}")
                    if ann.get("category") == "evidential_status" and ann.get("value") not in {
                        "independently corroborated", "uncorroborated", "disputed", "unavailable"
                    }:
                        errors.append(f"{doc_id}: bad evidential_status value: {ann.get('value')!r}")

    for doc_id in sorted(manifest_ids - ingested_ids):
        errors.append(f"{doc_id}: in manifest but not ingested")

    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate the corpus.")
    parser.add_argument("--corpus-dir", default="corpus", help="Corpus directory")
    args = parser.parse_args(argv)
    errors = validate_corpus(Path(args.corpus_dir))
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("corpus valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
