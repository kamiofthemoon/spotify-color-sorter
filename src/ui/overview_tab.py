"""Overview tab: the cover grid and two charts of the library's colors."""

import plotly.express as px
import streamlit as st

from src.ui.components import cover_grid
from src.ui.preset_style import PRESET_STYLES, used_presets


def _preset_bar(preset_counts: dict[str, int]) -> None:
    """Bar chart of how many tracks fall into each preset color."""
    names = used_presets(preset_counts)
    if not names:
        st.caption("No preset colors to show.")
        return
    fig = px.bar(x=names, y=[preset_counts[name] for name in names])
    fig.update_traces(marker_color=[PRESET_STYLES[name].color for name in names])
    fig.update_layout(xaxis_title="Preset", yaxis_title="Tracks")
    st.plotly_chart(fig, width="stretch")


def _color_wheel(palette_points: list[tuple[float, float]]) -> None:
    """Polar scatter of cover colors: angle is hue, radius is saturation."""
    if not palette_points:
        st.caption("No palette colors to show.")
        return
    hues = [hue for hue, _ in palette_points]
    saturations = [saturation for _, saturation in palette_points]
    # the HSV scale paints each point in its own hue, matching the wheel
    fig = px.scatter_polar(
        theta=hues,
        r=saturations,
        color=hues,
        color_continuous_scale="HSV",
        range_color=[0, 360],
        range_r=[0, 1],
    )
    fig.update_traces(marker_size=10)
    fig.update_layout(polar_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
    st.plotly_chart(fig, width="stretch")


def render(result, exporter, can_modify) -> None:  # pylint: disable=unused-argument
    """Show the cover grid and the two color charts."""
    if result is None:
        st.info("Run the analysis first.")
        return

    st.subheader("Covers")
    cover_grid(result.tracks)

    left, right = st.columns(2)
    with left:
        st.subheader("Tracks per preset")
        _preset_bar(result.preset_counts)
    with right:
        st.subheader("Color wheel")
        _color_wheel(result.palette_points)
