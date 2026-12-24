"""Overview tab: the cover grid and two charts of the library's colors."""

import plotly.express as px
import streamlit as st

from src.ui.components import cover_grid

# Display color of each preset, used to paint the bar chart.
PRESET_COLOR = {
    "Red": "#e74c3c",
    "Orange": "#e67e22",
    "Yellow": "#f1c40f",
    "Green": "#2ecc71",
    "Blue": "#3498db",
    "Purple": "#9b59b6",
    "Pink": "#ff79c6",
    "Brown": "#8d6e63",
    "Black": "#2c3e50",
    "White": "#ecf0f1",
    "Gray": "#95a5a6",
}


def _preset_bar(preset_counts: dict[str, int]) -> None:
    """Bar chart of how many tracks fall into each preset color."""
    counts = {name: n for name, n in preset_counts.items() if n > 0}
    if not counts:
        st.caption("No preset colors to show.")
        return
    names = list(counts)
    fig = px.bar(x=names, y=[counts[name] for name in names])
    fig.update_traces(marker_color=[PRESET_COLOR[name] for name in names])
    fig.update_layout(xaxis_title="Preset", yaxis_title="Tracks")
    st.plotly_chart(fig, width="stretch")


def _color_wheel(palette_points: list[tuple[float, float]]) -> None:
    """Polar scatter of cover colors: angle is hue, radius is saturation."""
    if not palette_points:
        st.caption("No palette colors to show.")
        return
    hues = [hue for hue, _ in palette_points]
    saturations = [saturation for _, saturation in palette_points]
    fig = px.scatter_polar(theta=hues, r=saturations)
    fig.update_layout(polar={"radialaxis": {"range": [0, 1]}})
    st.plotly_chart(fig, width="stretch")


def render(result, exporter) -> None:  # pylint: disable=unused-argument
    """Show the cover grid and the two color charts."""
    if result is None:
        st.info("Run the analysis first.")
        return

    st.subheader("Covers")
    cover_grid(result.tracks, key_prefix="overview")

    left, right = st.columns(2)
    with left:
        st.subheader("Tracks per preset")
        _preset_bar(result.preset_counts)
    with right:
        st.subheader("Color wheel")
        _color_wheel(result.palette_points)
