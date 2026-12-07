"""Ingestion for the allegation-linguistics corpus.

Reads a manifest (JSON list of documents), copies each source text
into data/raw/ (never overwriting an existing file with different
content), writes a normalized processed copy into data/processed/,
splits it into segments, runs the rule-based annotator, and writes
metadata + annotations into data/metadata/ and data/annotated/.

Nothing here touches a database: the database records provenance;
the files are the corpus. To load the metadata into PostgreSQL,
use corpus/database/schema.sql and your own loader.

Standard library only. Run from the repo root:
    python3 -m corpus.scripts.ingest --manifest corpus/data/manifest.json --corpus-dir corpus
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from .annotate import annotate_text
from .normalize import normalize, split_segments


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ingest_document(entry, corpus_dir: Path):
    """Ingest one manifest entry. Returns its metadata record."""
    source = Path(entry["source_path"])
    if not source.exists():
        raise FileNotFoundError(f"source text not found: {source}")
    raw_bytes = source.read_bytes()
    digest = sha256_hex(raw_bytes)
    text = raw_bytes.decode("utf-8")

    raw_dir = corpus_dir / "data" / "raw"
    processed_dir = corpus_dir / "data" / "processed"
    annotated_dir = corpus_dir / "data" / "annotated"
    metadata_dir = corpus_dir / "data" / "metadata"
    for d in (raw_dir, processed_dir, annotated_dir, metadata_dir):
        d.mkdir(parents=True, exist_ok=True)

    raw_path = raw_dir / f"{entry['document_id']}.txt"
    if raw_path.exists() and sha256_hex(raw_path.read_bytes()) != digest:
        raise ValueError(
            f"refusing to overwrite {raw_path}: existing content differs "
            f"(originals are never overwritten; use a new version instead)"
        )
    raw_path.write_bytes(raw_bytes)

    normalized, changes = normalize(text)
    processed_path = processed_dir / f"{entry['document_id']}.txt"
    processed_path.write_text(normalized, encoding="utf-8")

    segments = split_segments(normalized)
    annotated = annotate_text(normalized)
    annotated_path = annotated_dir / f"{entry['document_id']}.json"
    annotated_path.write_text(json.dumps(annotated, indent=2), encoding="utf-8")

    # Paths are stored relative to the corpus directory, so metadata
    # stays portable: validation resolves them against corpus_dir,
    # not against whatever directory the tool was run from.
    record = {
        "document_id": entry["document_id"],
        "participant_id": entry["participant_id"],
        "event_id": entry.get("event_id"),
        "document_type": entry["document_type"],
        "genre": entry.get("genre", ""),
        "language": entry.get("language", "en"),
        "source_category": entry.get("source_category", "unknown"),
        "raw_path": str(raw_path.relative_to(corpus_dir)),
        "processed_path": str(processed_path.relative_to(corpus_dir)),
        "sha256": digest,
        "normalization_changes": changes,
        "segment_count": len(segments),
    }
    metadata_path = metadata_dir / f"{entry['document_id']}.json"
    metadata_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def ingest_manifest(manifest_path: Path, corpus_dir: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = [ingest_document(entry, corpus_dir) for entry in manifest]
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ingest corpus documents.")
    parser.add_argument("--manifest", required=True, help="JSON manifest path")
    parser.add_argument("--corpus-dir", default="corpus", help="Corpus directory")
    args = parser.parse_args(argv)
    records = ingest_manifest(Path(args.manifest), Path(args.corpus_dir))
    for record in records:
        print(f"{record['document_id']}: {record['segment_count']} segments, sha256 {record['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
