"""Compare palette extraction methods on manually labeled covers.

Run from the project root:
    python scripts/evaluate.py
"""

import csv
from collections import Counter

from src.colors.extraction import extract_palette, extract_palette_colorthief
from src.colors.presets import PRESETS

LABELS = "data/labels.csv"
NONE = "none"  # no preset, in a confusion pair
EXTRACTORS = {"k-means": extract_palette, "median cut": extract_palette_colorthief}
VARIANTS = [
    "k-means",
    "k-means + saturation",
    "median cut",
    "median cut + saturation",
]


def read_labels(path):
    """Labeled covers: album_id, album_name and the expected presets as a set."""
    rows = []
    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            expected = set()
            for name in row["expected_colors"].split(";"):
                name = name.strip()
                if not name:
                    continue
                if name not in PRESETS:
                    raise ValueError(
                        f"Unknown preset {name!r} for album {row['album_id']}"
                    )
                expected.add(name)
            rows.append(
                {
                    "album_id": row["album_id"],
                    "album_name": row["album_name"],
                    "expected": expected,
                }
            )
    return rows


def jaccard(expected, predicted):
    """Shared presets divided by all presets; 1.0 when both are empty."""
    union = expected | predicted
    if not union:
        return 1.0
    return len(expected & predicted) / len(union)


def confusions(expected, predicted):
    """(expected, predicted) pairs that went wrong for one cover."""
    missed = sorted(expected - predicted)
    extra = sorted(predicted - expected)
    if not missed and not extra:
        return []
    # a missed preset with nothing extra, or the opposite, is paired with "none"
    if not missed:
        missed = [NONE]
    if not extra:
        extra = [NONE]
    return [(m, e) for m in missed for e in extra]


def summarize(pairs):
    """Accuracy, mean overlap and the 5 most frequent confusions of one variant."""
    # pairs is a list of (expected, predicted), one per cover
    exact_matches = 0
    total_overlap = 0
    counter = Counter()
    total = 0

    for expected, predicted in pairs:
        if expected == predicted:
            exact_matches = exact_matches + 1
        total_overlap = total_overlap + jaccard(expected, predicted)
        counter.update(confusions(expected, predicted))

        total = total + 1

    if total == 0:
        return {"accuracy": 0.0, "overlap": 0.0, "confusions": []}

    return {
        "accuracy": exact_matches / total,
        "overlap": total_overlap / total,
        "confusions": counter.most_common(5),
    }
