"""Tests for the evaluation scores in scripts/evaluate.py."""

import pytest

from scripts.evaluate import NONE, confusions, jaccard, read_labels, summarize

HEADER = "album_id,album_name,artist,spotify_url,expected_colors\n"


def _write_labels(tmp_path, lines):
    """Labels file with the real header and the given rows."""
    path = tmp_path / "labels.csv"
    path.write_text(HEADER + "".join(lines), encoding="utf-8")
    return path


def test_read_labels_splits_presets(tmp_path):
    path = _write_labels(tmp_path, ["a1,Album 1,Artist,url,Black;Blue\n"])
    rows = read_labels(path)
    assert rows == [
        {"album_id": "a1", "album_name": "Album 1", "expected": {"Black", "Blue"}}
    ]


def test_read_labels_strips_spaces_and_skips_empty_names(tmp_path):
    path = _write_labels(tmp_path, ['a1,Album 1,Artist,url," Red ; ;White"\n'])
    assert read_labels(path)[0]["expected"] == {"Red", "White"}


def test_read_labels_keeps_every_row(tmp_path):
    path = _write_labels(
        tmp_path, ["a1,Album 1,Artist,url,Red\n", "a2,Album 2,Artist,url,Green\n"]
    )
    rows = read_labels(path)
    assert [row["album_id"] for row in rows] == ["a1", "a2"]


def test_read_labels_rejects_unknown_preset(tmp_path):
    path = _write_labels(tmp_path, ["a1,Album 1,Artist,url,Grey\n"])
    with pytest.raises(ValueError, match="Grey"):
        read_labels(path)


def test_jaccard_identical_sets():
    assert jaccard({"Red", "Blue"}, {"Red", "Blue"}) == 1.0


def test_jaccard_disjoint_sets():
    assert jaccard({"Brown"}, {"Orange"}) == 0.0


def test_jaccard_partial_overlap():
    assert jaccard({"White", "Red"}, {"White"}) == 0.5


def test_jaccard_both_empty():
    assert jaccard(set(), set()) == 1.0


def test_confusions_correct_prediction():
    assert confusions({"Red"}, {"Red"}) == []


def test_confusions_swapped_preset():
    assert confusions({"Brown"}, {"Orange"}) == [("Brown", "Orange")]


def test_confusions_missed_preset():
    assert confusions({"White", "Red"}, {"White"}) == [("Red", NONE)]


def test_confusions_extra_preset():
    assert confusions({"White"}, {"White", "Red"}) == [(NONE, "Red")]


def test_confusions_pairs_every_missed_with_every_extra():
    assert confusions({"Red", "Blue"}, {"Green"}) == [
        ("Blue", "Green"),
        ("Red", "Green"),
    ]


def test_summarize_scores():
    pairs = [
        ({"Black", "Blue"}, {"Black", "Blue"}),
        ({"Brown"}, {"Orange"}),
        ({"White", "Red"}, {"White"}),
        ({"Brown"}, {"Orange"}),
    ]
    summary = summarize(pairs)
    assert summary["accuracy"] == pytest.approx(0.25)
    assert summary["overlap"] == pytest.approx(0.375)
    assert summary["confusions"][0] == (("Brown", "Orange"), 2)


def test_summarize_no_pairs():
    assert summarize([]) == {"accuracy": 0.0, "overlap": 0.0, "confusions": []}
