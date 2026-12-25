"""Compare palette extraction methods on manually labeled covers.

Run from the project root:
    python -m scripts.evaluate
"""

import csv
from collections import Counter

import requests

from src.colors.extraction import extract_palette, extract_palette_colorthief
from src.colors.presets import PRESETS, classify_palette
from src.services.analysis import download_image
from src.spotify.client import SpotifyClient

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


def predict(image):
    """Predicted presets of one cover, for each of the four variants."""
    predictions = {}
    for name, extract in EXTRACTORS.items():
        # the palette is extracted once; weighting only changes the classification
        palette = extract(image)
        predictions[name] = set(classify_palette(palette))
        predictions[name + " + saturation"] = set(
            classify_palette(palette, weight_by_saturation=True)
        )
    return predictions


def load_cover(client, album_id):
    """Cover image of an album, or None if it has no cover or cannot be downloaded."""
    url = client.album_image_url(album_id)
    if url is None:
        return None
    try:
        return download_image(url)
    except (requests.RequestException, OSError):
        return None


def evaluate(rows, client):
    """(expected, predicted) pairs per variant, and the albums that failed."""
    results = {name: [] for name in VARIANTS}
    failed = []
    for i, row in enumerate(rows, start=1):
        print(f"{i}/{len(rows)} {row['album_name']}")
        image = load_cover(client, row["album_id"])

        # a missing cover is counted, not scored
        if image is None:
            failed.append(row["album_name"])
            continue

        predictions = predict(image)
        for name in VARIANTS:
            results[name].append((row["expected"], predictions[name]))
    return results, failed


def print_summary(results, failed):
    """Print accuracy, overlap and frequent confusions of each variant."""
    print(f"\n{'Variant':<26} {'Accuracy':>8} {'Overlap':>8}")
    for name in VARIANTS:
        summary = summarize(results[name])
        print(f"{name:<26} {summary['accuracy']:>8.1%} {summary['overlap']:>8.1%}")
        # the most frequent mistakes, indented under their variant
        for (expected, predicted), count in summary["confusions"]:
            print(f"    {expected} -> {predicted}: {count}")

    if failed:
        print(f"\nSkipped {len(failed)} cover(s): {', '.join(failed)}")


def main():
    """Run every variant on the labeled covers and print the scores."""
    client = SpotifyClient()
    rows = read_labels(LABELS)
    results, failed = evaluate(rows, client)
    print_summary(results, failed)


if __name__ == "__main__":
    main()
