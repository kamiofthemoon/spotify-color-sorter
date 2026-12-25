"""Tests for scripts/evaluate.py."""

import pytest
from PIL import Image

from scripts import evaluate as evaluate_module
from scripts.evaluate import (
    NONE,
    VARIANTS,
    confusions,
    evaluate,
    jaccard,
    load_cover,
    predict,
    print_summary,
    read_labels,
    summarize,
)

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


RED = (220, 30, 30)
BLUE = (30, 60, 220)


class _FakeClient:  # pylint: disable=too-few-public-methods
    """Spotify client stand-in: album id -> made-up cover URL."""

    def __init__(self, urls):
        self.urls = urls

    def album_image_url(self, album_id):
        """Made-up URL of the album, or None like an album without a cover."""
        return self.urls.get(album_id)


def _fake_download(url):
    """Solid image chosen by URL; "broken" fails like a bad download."""
    if url == "broken":
        raise OSError("not an image")
    if url == "red":
        return Image.new("RGB", (64, 64), RED)
    return Image.new("RGB", (64, 64), BLUE)


def _row(album_id, expected):
    return {
        "album_id": album_id,
        "album_name": f"Album {album_id}",
        "expected": expected,
    }


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    # evaluate.py has its own copy of the name, so it is replaced there
    monkeypatch.setattr(evaluate_module, "download_image", _fake_download)


def test_predict_has_every_variant():
    assert set(predict(Image.new("RGB", (64, 64), RED))) == set(VARIANTS)


def test_predict_solid_red():
    for presets in predict(Image.new("RGB", (64, 64), RED)).values():
        assert presets == {"Red"}


def test_load_cover_returns_image():
    assert load_cover(_FakeClient({"a1": "red"}), "a1").size == (64, 64)


def test_load_cover_without_url():
    assert load_cover(_FakeClient({}), "a1") is None


def test_load_cover_broken_image():
    assert load_cover(_FakeClient({"a1": "broken"}), "a1") is None


def test_evaluate_pairs_and_failed(capsys):
    client = _FakeClient({"a1": "red", "a2": "blue"})
    rows = [_row("a1", {"Red"}), _row("a2", {"Blue"}), _row("a3", {"Green"})]
    results, failed = evaluate(rows, client)
    assert failed == ["Album a3"]
    for name in VARIANTS:
        assert results[name] == [({"Red"}, {"Red"}), ({"Blue"}, {"Blue"})]
    assert "3/3 Album a3" in capsys.readouterr().out


def test_print_summary_output(capsys):
    pairs = [({"Brown"}, {"Orange"}), ({"Red"}, {"Red"})]
    print_summary({name: pairs for name in VARIANTS}, ["Album X"])
    out = capsys.readouterr().out
    assert out.count("50.0%") == 2 * len(VARIANTS)
    assert "Brown -> Orange: 1" in out
    assert "Skipped 1 cover(s): Album X" in out
