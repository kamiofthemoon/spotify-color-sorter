from src.ui import overview_tab
from tests.fakes import make_result, run_app


def test_overview_shows_charts_above_the_covers():
    app = run_app(overview_tab.render, make_result())
    headers = [header.value for header in app.subheader]
    assert headers == ["Tracks per preset", "Color wheel", "Covers"]
    assert len(app.get("plotly_chart")) == 2
    assert len(app.get("image")) == 6


def test_overview_of_an_empty_playlist():
    result = make_result(tracks=[], preset_counts={}, palette_points=[])
    app = run_app(overview_tab.render, result)
    captions = [caption.value for caption in app.caption]
    assert captions == ["No preset colors to show.", "No palette colors to show."]
