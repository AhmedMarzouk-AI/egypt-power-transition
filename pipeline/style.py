"""One place for figure style, so every chart in the repository looks related."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK = "#1b1f24"
MUTED = "#5b6470"
GRID = "#e3e6ea"
ACCENT = "#0b5fff"
WARN = "#c2410c"

SOURCE_COLORS = {
    "Gas": "#8a8f98",
    "Other fossil": "#c9a227",
    "Oil products": "#c9a227",
    "Coal": "#4a4a4a",
    "Hydro": "#1f7ae0",
    "Solar": "#f0a202",
    "Wind": "#2a9d8f",
    "Bioenergy": "#6b8e23",
}


def setup() -> None:
    plt.rcParams.update({
        "figure.dpi": 140,
        "savefig.dpi": 140,
        "font.size": 10,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK,
        "axes.titlesize": 12.5,
        "axes.titleweight": "600",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "legend.frameon": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def finish(fig, path, source_note: str) -> None:
    """Add the provenance line every chart needs and save it."""
    fig.text(0.005, 0.005, source_note, fontsize=7.5, color=MUTED, ha="left", va="bottom")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  wrote {path}")
