"""Genre (Layer 0) calibration on synthetic samples only.

Ground truth by construction. No real user submissions, ever.
Reports genre accuracy, family accuracy, confusion, majority
baseline, and miss direction: directive read as account (gates
fail open, source/agency readings applied to a directive) vs
account read as directive (readings wrongly suppressed).
"""

import json
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from corpus.scripts.document_genre import GENRE_FAMILIES, classify_genre


def run(path="calibration/genre-dataset.json"):
    data = json.loads(pathlib.Path(path).read_text())
    samples = data["samples"]
    confusion = Counter()
    per_genre = {}
    correct = family_correct = 0
    fail_open = wrongly_suppressed = 0
    for sample in samples:
        result = classify_genre(sample["text"])
        predicted = result["primary"]
        truth = sample["genre"]
        confusion[(truth, predicted)] += 1
        stats = per_genre.setdefault(truth, [0, 0])
        stats[1] += 1
        if predicted == truth:
            correct += 1
            stats[0] += 1
        if GENRE_FAMILIES[predicted] == GENRE_FAMILIES[truth]:
            family_correct += 1
        if GENRE_FAMILIES[truth] == "directive" and GENRE_FAMILIES[predicted] == "account":
            fail_open += 1
        if GENRE_FAMILIES[truth] == "account" and GENRE_FAMILIES[predicted] == "directive":
            wrongly_suppressed += 1
    total = len(samples)
    majority = Counter(s["genre"] for s in samples).most_common(1)[0][1]
    return {
        "total": total,
        "genre_accuracy": round(correct / total, 3),
        "family_accuracy": round(family_correct / total, 3),
        "majority_baseline": round(majority / total, 3),
        "per_genre": {g: f"{c}/{n}" for g, (c, n) in sorted(per_genre.items())},
        "confusion": {f"{t}->{p}": n for (t, p), n in sorted(confusion.items()) if t != p},
        "directive_read_as_account_fail_open": fail_open,
        "account_read_as_directive_wrongly_suppressed": wrongly_suppressed,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
