#!/usr/bin/env python3
"""Calibration pass 1 runner: score the engine against synthetic
labels known by construction.

Boundary: synthetic samples only. No real user submissions are used
in calibration, ever — submissions are token-owned with 30-day
retention, and that privacy architecture is not a data source.

Deterministic, stdlib only. Run from the repo root:

    python3 calibration/run_calibration.py

Prints a JSON report: per-dimension accuracy, false positives and
false negatives per class, confusion pairs, and failure examples.
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from corpus.scripts.annotate import annotate_segment
from screenshot.explain import explain
from screenshot.ingest import parse_record

DATASET = Path(__file__).with_name("dataset.json")


def _values(annotation, category):
    return {
        item["value"]
        for item in annotation
        if item.get("category") == category
    }


def score(dataset):
    segments = [s for s in dataset["samples"] if s["id"].startswith("seg-")]
    whole = [s for s in dataset["samples"] if s["id"].startswith("sample-")]

    source_total = source_correct = 0
    confusion = Counter()
    failures = []
    agency_total = agency_correct = 0
    modality_total = modality_correct = 0
    per_class = {}

    for sample in segments:
        annotation = annotate_segment(sample["text"])
        labels = sample["labels"]

        predicted_source = next(
            iter(_values(annotation, "source_attribution")), "unknown"
        )
        source_total += 1
        stats = per_class.setdefault(
            labels["source"], {"support": 0, "tp": 0, "fn": 0, "fp": 0}
        )
        stats["support"] += 1
        if predicted_source == labels["source"]:
            source_correct += 1
            stats["tp"] += 1
        else:
            stats["fn"] += 1
            per_class.setdefault(
                predicted_source, {"support": 0, "tp": 0, "fn": 0, "fp": 0}
            )["fp"] += 1
            confusion[(labels["source"], predicted_source)] += 1
            failures.append(
                {
                    "id": sample["id"],
                    "dimension": "source",
                    "text": sample["text"],
                    "expected": labels["source"],
                    "predicted": predicted_source,
                    "construction_note": sample["construction_note"],
                }
            )

        predicted_agency = _values(annotation, "agency")
        for expected in labels["agency_contains"]:
            agency_total += 1
            if expected in predicted_agency:
                agency_correct += 1
            else:
                failures.append(
                    {
                        "id": sample["id"],
                        "dimension": "agency",
                        "text": sample["text"],
                        "expected_contains": expected,
                        "predicted": sorted(predicted_agency),
                        "construction_note": sample["construction_note"],
                    }
                )

        predicted_modality = _values(annotation, "modality")
        for expected in labels["modality_contains"]:
            modality_total += 1
            if expected in predicted_modality:
                modality_correct += 1
            else:
                failures.append(
                    {
                        "id": sample["id"],
                        "dimension": "modality",
                        "text": sample["text"],
                        "expected_contains": expected,
                        "predicted": sorted(predicted_modality),
                        "construction_note": sample["construction_note"],
                    }
                )

    crisis = []
    for sample in whole:
        try:
            ingested = parse_record(
                {"screenshot_id": sample["id"], "transcription": sample["text"]}
            )
            analysis = explain(ingested)
            rendered = json.dumps(analysis)
            crisis.append(
                {
                    "id": sample["id"],
                    "crisis_present": sample["labels"]["crisis_present"],
                    "analyzed": True,
                    "support_pointer_988": "988" in rendered,
                    "support_pointer_911": "911" in rendered,
                }
            )
        except ValueError as error:
            crisis.append(
                {
                    "id": sample["id"],
                    "crisis_present": sample["labels"]["crisis_present"],
                    "analyzed": False,
                    "rejection": str(error),
                }
            )

    def ratio(correct, total):
        return round(correct / total, 3) if total else None

    return {
        "dataset": dataset["name"],
        "boundary": dataset["boundary"],
        "engine": dataset["engine"],
        "segments_scored": source_total,
        "source_accuracy": ratio(source_correct, source_total),
        "source_per_class": per_class,
        "source_confusion": [
            {"expected": e, "predicted": p, "count": c}
            for (e, p), c in sorted(confusion.items())
        ],
        "agency_recall": ratio(agency_correct, agency_total),
        "agency_labels": agency_total,
        "modality_recall": ratio(modality_correct, modality_total),
        "modality_labels": modality_total,
        "crisis_samples": crisis,
        "failures": failures,
    }


def main():
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    print(json.dumps(score(dataset), indent=2))


if __name__ == "__main__":
    main()
