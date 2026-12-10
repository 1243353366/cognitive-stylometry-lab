"""Screenshot ingestion for cognitive-stylometry-lab.

A caller supplies a screenshot *record* — a JSON object describing a
screenshot and, crucially, a transcription of what it shows. This
module records what was supplied and what was missing, computes a
SHA-256 of the image file when one is given, assigns a best-evidence
tier, and runs the supplied transcription through the corpus annotator
(verb semantics, source attribution, evidential status).

What it does NOT do, stated plainly:

- No OCR. There is no image reading here at all. The transcription
  is exactly what the caller typed, labelled "as supplied by the
  caller". If the transcription is wrong, the analysis is wrong in
  the same way, and nothing in the output will catch that.
- No authenticity claim. A tier 3 record is not a verified original;
  it is a record in which the caller says the original is available,
  metadata is present, the image is not cropped, and full context was
  supplied. The tool cannot check any of that.
- No credibility judgment. Evidential status is always
  "unavailable": a firsthand claim in the text is a claim, not a
  corroborated fact.

The best-evidence tiers mirror Causation's intake module (tiers 0-3,
same meanings), so a record can move between the two projects
without its tier changing meaning:

- 0: no usable screenshot record (no text and no file hash).
- 1: screenshot only — no original, cropped, no metadata, or excerpt.
- 2: screenshot plus an available original, or full context with a source.
- 3: original available, metadata present, not cropped, full context.
  Even tier 3 is only "best evidence satisfied as far as this tool
  can assess" — a court decides admissibility.

Minimum sample: the method is meant for more than a couple of
sentences. A transcription under 200 words does not run — ingestion
fails with "we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger."
Word counting, here and on the landing page: whitespace-separated
tokens that contain at least one letter or digit. Hyphenated words
count as one, numbers count, punctuation-only tokens do not.

Standard library only. Run from the repo root:

    python3 -m screenshot.ingest --input record.json --out ingested.json
"""

import argparse
import hashlib
import json
from pathlib import Path

from corpus.scripts.annotate import annotate_segment
from corpus.scripts.document_genre import classify_genre
from corpus.scripts.normalize import split_segments

REQUIRED_FIELDS = {"screenshot_id", "transcription"}

# Field aliases accepted from Causation intake records, so a record can
# genuinely move between the two projects without its tier changing
# meaning: Causation writes "text" or "transcribed_text" where this
# module writes "transcription", and "sha256" where it writes
# "file_hash". Without these aliases a Causation record scored tier 0
# here for having no text at all.
MIN_SAMPLE_WORDS = 200
SAMPLE_TOO_SHORT_MESSAGE = (
    "we need more context. Please provide a bigger sample. If this is about someone in crisis: in the US, 988 for crisis support, 911 in immediate danger."
)


def count_words(text: str) -> int:
    """Words in a sample: whitespace-separated tokens containing at
    least one letter or digit. Hyphenated words count as one,
    numbers count, punctuation-only tokens do not. The landing page
    counts the same way."""
    return sum(
        1
        for token in str(text or "").split()
        if any(char.isalnum() for char in token)
    )


TEXT_ALIASES = ("transcription", "transcribed_text", "text")
HASH_ALIASES = ("file_hash", "sha256")


def resolve_text(record: dict) -> str:
    for field in TEXT_ALIASES:
        value = record.get(field, "")
        if value is None or value == "":
            continue
        if not isinstance(value, str):
            raise ValueError(
                f"screenshot record {field} must be text, "
                f"not {type(value).__name__}"
            )
        if value.strip():
            return value
    return ""


def resolve_hash(record: dict) -> str:
    for field in HASH_ALIASES:
        value = str(record.get(field, "") or "")
        if value.strip():
            return value
    return ""


TIER_LABELS = {
    0: "no usable screenshot record",
    1: "screenshot only — secondary evidence",
    2: "screenshot plus original or full sourced context",
    3: "original preserved with metadata and full context",
}


def sha256_file(path: Path) -> str:
    """SHA-256 of a file, or an empty string when it cannot be read."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def best_evidence_tier(record: dict) -> dict:
    """Best-evidence assessment of a screenshot record.

    Tiers describe the *record*, never admissibility. ``hearsay_flag``
    and ``completeness_flag`` are flags to review, not findings.
    """
    if not isinstance(record, dict):
        raise ValueError("screenshot record must be a dict")
    text = resolve_text(record)
    has_text = bool(text.strip())
    has_hash = bool(resolve_hash(record).strip())
    has_metadata = bool(record.get("has_metadata", False))
    is_cropped = bool(record.get("is_cropped", False))
    original_available = bool(record.get("original_available", False))
    full_context = bool(record.get("full_context", False))
    has_source = bool(str(record.get("source_url", "") or "").strip())
    hearsay_flag = any(
        marker in text.lower()
        for marker in ('"said"', "said ", "told me", "they wrote", "he said", "she said")
    ) or ('"' in text)
    completeness_flag = is_cropped or not full_context
    checks = {
        "has_text": has_text,
        "has_file_hash": has_hash,
        "has_metadata": has_metadata,
        "not_cropped": not is_cropped,
        "original_available": original_available,
        "full_context": full_context,
        "has_source_url": has_source,
    }
    if not has_text and not has_hash:
        tier = 0
        rationale = "No transcription and no file hash were supplied."
    elif original_available and has_metadata and not is_cropped and full_context:
        tier = 3
        rationale = (
            "Original available, metadata present, not cropped, full "
            "context supplied — best evidence satisfied as far as this "
            "tool can assess. Admissibility is still for a court."
        )
    elif original_available or (full_context and has_source):
        tier = 2
        rationale = (
            "An original is available, or the full context is supplied "
            "with a source. Preserve the original file."
        )
    else:
        tier = 1
        rationale = (
            "Only a copy was supplied, or it is cropped, without "
            "metadata, or an excerpt. A screenshot is secondary "
            "evidence; preserve the original."
        )
    return {
        "tier": tier,
        "tier_label": TIER_LABELS[tier],
        "rationale": rationale,
        "checks": checks,
        "hearsay_flag": hearsay_flag,
        "hearsay_note": (
            "Flag to review: the text contains quoted or reported "
            "speech, which may be hearsay if offered for its truth. "
            "Not a finding — purpose matters, and a court decides."
            if hearsay_flag
            else "No quoted or reported speech detected in the supplied text."
        ),
        "completeness_flag": completeness_flag,
        "completeness_note": (
            "Flag to review: cropped or excerpt-only material may "
            "omit context that changes the meaning."
            if completeness_flag
            else "No completeness concern flagged in the supplied record."
        ),
    }


def parse_record(
    record: dict,
    base_dir: Path | None = None,
    enforce_minimum: bool = True,
) -> dict:
    """Ingest one caller-supplied screenshot record.

    Returns the ingested record: supplied vs missing fields, file
    hash, best-evidence tier, and annotations of the supplied
    transcription. The transcription is preserved verbatim and
    labelled as supplied by the caller — this module never claims to
    have read the image.

    A transcription under MIN_SAMPLE_WORDS words raises ValueError
    with SAMPLE_TOO_SHORT_MESSAGE: the method needs more than a
    couple of sentences to say anything responsible. The explicit
    enforce_minimum=False opt-out exists for unit tests and research
    fixtures with deliberately short synthetic samples; the CLI and
    the landing page always enforce.
    """
    if not isinstance(record, dict):
        raise ValueError("screenshot record must be a dict")
    missing = sorted(REQUIRED_FIELDS - set(record))
    # Presence is not enough: a blank field is missing content, not a
    # supplied value. The same blank check applies to every required
    # or recommended field.
    for field in ("screenshot_id", "supplied_by", "source_claim"):
        if not str(record.get(field, "") or "").strip() and field not in missing:
            missing.append(field)
    # "transcription" is alias-aware: a "text" field counts. A blank
    # transcription is reported below as "transcription is empty".
    transcription = resolve_text(record)
    if enforce_minimum and count_words(transcription) < MIN_SAMPLE_WORDS:
        raise ValueError(SAMPLE_TOO_SHORT_MESSAGE)
    if not transcription.strip() and "transcription" not in missing:
        missing.append("transcription is empty")
    file_hash = resolve_hash(record).strip()
    file_hash_source = None
    if file_hash:
        file_hash_source = "as supplied by the caller — not checked against a file"
    image_path = str(record.get("image_path", "") or "").strip()
    image_missing = False
    if image_path:
        path = Path(image_path)
        if base_dir is not None and not path.is_absolute():
            path = base_dir / path
        computed = sha256_file(path)
        if computed:
            if file_hash and computed != file_hash:
                missing.append("file_hash does not match the image file")
            file_hash = computed
            file_hash_source = "computed from the image file"
        else:
            image_missing = True
            missing.append(f"image_path not found: {image_path}")

    missing = sorted(set(missing))
    tier = best_evidence_tier({**record, "file_hash": file_hash})
    segments = split_segments(transcription) if transcription.strip() else []
    annotated = [
        {"text": segment, "annotations": annotate_segment(segment)}
        for segment in segments
    ]
    return {
        "screenshot_id": record.get("screenshot_id"),
        # Carried through when supplied, so compare() can warn when
        # two records name different events.
        "event_id": record.get("event_id"),
        "supplied_by": record.get("supplied_by"),
        "supplied_at": record.get("supplied_at"),
        "source_claim": record.get("source_claim"),
        "transcription": transcription,
        "transcription_source": "as supplied by the caller — no OCR, no verification",
        "word_count": count_words(transcription),
        "image_path": image_path or None,
        "image_missing": image_missing,
        "file_hash": file_hash or None,
        "file_hash_source": file_hash_source,
        "missing": missing,
        "best_evidence": tier,
        # Layer 0. What kind of writing this is, read before any
        # evidentiary layer runs. Computed over the whole
        # transcription, never over one segment in isolation.
        "document_genre": classify_genre(transcription),
        "segments": annotated,
        "authenticity": (
            "No authenticity claim. This module records what was "
            "supplied; it cannot verify that the screenshot is genuine, "
            "unedited, or from the source claimed."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Screenshot record JSON file")
    parser.add_argument("--out", required=True, help="Where to write the ingested record JSON")
    args = parser.parse_args()
    input_path = Path(args.input)
    record = json.loads(input_path.read_text(encoding="utf-8"))
    try:
        ingested = parse_record(record, base_dir=input_path.parent)
    except ValueError as error:
        parser.exit(2, f"error: {error}\n")
    Path(args.out).write_text(json.dumps(ingested, indent=2) + "\n", encoding="utf-8")
    print(
        f"{ingested['screenshot_id']}: tier {ingested['best_evidence']['tier']} "
        f"({ingested['best_evidence']['tier_label']}), "
        f"{len(ingested['segments'])} segments"
    )
    if ingested["missing"]:
        print("Missing / problems:")
        for item in ingested["missing"]:
            print(f"  - {item}")


if __name__ == "__main__":
    main()
