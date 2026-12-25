"""BMI trend chart rendering.

Matplotlib is imported lazily so the rest of the app can run without it
installed (the UI shows a friendly message in that case).
"""
from __future__ import annotations

from datetime import datetime
from typing import Sequence

from shared_ui.theme import THEMES


def _parse_timestamp(value: str) -> datetime:
    # Stored as ISO-8601; support trailing 'Z' defensively.
    cleaned = value.replace("Z", "+00:00")
    return datetime.fromisoformat(cleaned)


def render_bmi_trend(records: Sequence[object], user_name: str) -> None:
    """Render a BMI trend chart for the given records.

    Each record is expected to have ``recorded_at`` and ``bmi`` attributes.
    """
    import matplotlib.dates as mdates
    import matplotlib.font_manager as font_manager
    import matplotlib.pyplot as plt

    if not records:
        raise ValueError("No records available to plot.")

    dates = [_parse_timestamp(r.recorded_at) for r in records]  # type: ignore[attr-defined]
    values = [float(r.bmi) for r in records]  # type: ignore[attr-defined]

    colors = THEMES["health"]
    available_fonts = {
        entry.name.casefold(): entry.name
        for entry in font_manager.fontManager.ttflist
    }
    chart_font = available_fonts.get("segoe ui", available_fonts.get("dejavu sans", "sans-serif"))
    plt.rcParams.update({
        "font.family": chart_font,
        "font.size": 10,
        "axes.labelcolor": colors["muted"],
        "text.color": colors["text"],
        "xtick.color": colors["muted"],
        "ytick.color": colors["muted"],
    })
    fig, ax = plt.subplots(figsize=(9, 5), facecolor=colors["background"])
    ax.set_facecolor(colors["surface"])
    ax.plot(
        dates, values, marker="o", markersize=7, linewidth=2.5,
        color=colors["accent"], markerfacecolor=colors["surface"],
        markeredgewidth=2, label="BMI", zorder=3,
    )

    # Reference bands for categories.
    ax.axhspan(0, 18.5, color=colors["bmi_underweight"], alpha=0.08, label="Underweight")
    ax.axhspan(18.5, 25, color=colors["bmi_normal"], alpha=0.08, label="Normal")
    ax.axhspan(25, 30, color=colors["bmi_overweight"], alpha=0.10, label="Overweight")
    ax.axhspan(30, max(max(values) + 5, 35), color=colors["bmi_obese"], alpha=0.08, label="Obese")

    ax.set_title(f"BMI trend for {user_name}", loc="left", fontsize=15, fontweight="bold", pad=18)
    ax.set_xlabel("Date")
    ax.set_ylabel("BMI")
    ax.grid(axis="y", color=colors["border"], linestyle="-", linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(colors["border"])
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate(rotation=30)

    # Deduplicate legend labels (bands create duplicates across redraws otherwise).
    handles, labels = ax.get_legend_handles_labels()
    seen = set()
    unique = []
    for handle, label in zip(handles, labels):
        if label in seen:
            continue
        seen.add(label)
        unique.append((handle, label))
    if unique:
        ax.legend(
            [h for h, _ in unique], [l for _, l in unique],
            loc="best", fontsize="small", frameon=True,
            facecolor=colors["surface"], edgecolor=colors["border"],
        )

    fig.tight_layout(pad=2)
    plt.show()
