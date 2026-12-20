"""Palette extraction from album covers."""

from dataclasses import dataclass, asdict

from src.colors.conversion import RGB, LAB

# Increment the version when the algorithm changes to invalidate cached palettes.
METHOD = "kmeans-v1"


@dataclass(frozen=True)
class PaletteColor:
    """One color of a cover and the part of the image it covers."""

    rgb: RGB
    lab: LAB
    share: float


def _color_from_dict(data: dict) -> PaletteColor:
    """Convert a dictionary into a PaletteColor;  JSON lists become tuples again."""
    return PaletteColor(
        rgb=tuple(data["rgb"]), lab=tuple(data["lab"]), share=data["share"]
    )


@dataclass(frozen=True)
class Palette:
    """Colors of a cover, sorted by share(largest first), plus an optional accent."""

    colors: tuple[PaletteColor, ...]
    accent: PaletteColor | None = None

    @property
    def dominant(self) -> PaletteColor:
        """Return the most dominant color in this palette."""
        return self.colors[0]

    def to_dict(self) -> dict:
        """Convert the palette into a dictionary."""
        accent = asdict(self.accent) if self.accent is not None else None
        return {"colors": [asdict(color) for color in self.colors], "accent": accent}

    @classmethod
    def from_dict(cls, data: dict) -> "Palette":
        """Inverse of to_dict; JSON lists become tuples again."""
        # transform color list in a PaletteColor tuple
        colors = tuple(_color_from_dict(color) for color in data["colors"])
        # transform accent, in case it exists
        accent = (
            _color_from_dict(data["accent"]) if data["accent"] is not None else None
        )
        return cls(colors=colors, accent=accent)
