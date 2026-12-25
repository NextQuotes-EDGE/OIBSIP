"""Shared Tkinter themes for the desktop applications."""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import font, ttk

THEMES: dict[str, dict[str, str]] = {
    "emerald": {
        "background": "#101820",
        "surface": "#192B35",
        "card": "#203641",
        "accent": "#10B981",
        "accent_hover": "#059669",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "white": "#FFFFFF",
        "border": "#334155",
        "danger": "#EF4444",
        "warning": "#F59E0B",
        "success": "#10B981",
    },
    "health": {
        "background": "#F4F7FB",
        "surface": "#FFFFFF",
        "card": "#FFFFFF",
        "accent": "#2563EB",
        "accent_hover": "#1D4ED8",
        "text": "#172B4D",
        "muted": "#64748B",
        "white": "#FFFFFF",
        "border": "#E2E8F0",
        "danger": "#DC2626",
        "warning": "#F59E0B",
        "success": "#16A34A",
        "bmi_underweight": "#3B82F6",
        "bmi_normal": "#16A34A",
        "bmi_overweight": "#F59E0B",
        "bmi_overweight_text": "#B45309",
        "bmi_obese": "#DC2626",
        "bmi_underweight_bg": "#EFF6FF",
        "bmi_normal_bg": "#F0FDF4",
        "bmi_overweight_bg": "#FFFBEB",
        "bmi_obese_bg": "#FEF2F2",
    },
    "indigo": {
        "background": "#111827",
        "surface": "#172033",
        "card": "#1F2937",
        "accent": "#6366F1",
        "accent_hover": "#4F46E5",
        "text": "#F9FAFB",
        "muted": "#9CA3AF",
        "white": "#FFFFFF",
        "border": "#374151",
        "danger": "#EF4444",
        "warning": "#F59E0B",
        "success": "#22C55E",
        "online": "#22C55E",
        "offline": "#EF4444",
        "own_message": "#4F46E5",
        "own_message_meta": "#C7D2FE",
        "other_message": "#374151",
    },
}


def _font_family(root: tk.Misc) -> str:
    available = {name.casefold(): name for name in font.families(root)}
    for candidate in ("Segoe UI", "Inter", "DejaVu Sans", "Liberation Sans"):
        if candidate.casefold() in available:
            return available[candidate.casefold()]
    return "TkDefaultFont"


def apply_theme(root: tk.Tk, theme_name: str) -> dict[str, str]:
    """Apply a shared ttk style and return the selected color tokens."""
    colors = THEMES[theme_name]
    family = _font_family(root)
    root.configure(background=colors["background"])
    root.option_add("*Font", (family, 10))
    root.option_add("*tearOff", False)

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure(".", font=(family, 10), foreground=colors["text"])
    style.configure("TFrame", background=colors["background"])
    style.configure("Surface.TFrame", background=colors["surface"])
    style.configure("Card.TFrame", background=colors["card"])
    style.configure("TLabel", background=colors["background"], foreground=colors["text"])
    style.configure("Muted.TLabel", background=colors["background"], foreground=colors["muted"])
    style.configure("Card.TLabel", background=colors["card"], foreground=colors["text"])
    style.configure("CardMuted.TLabel", background=colors["card"], foreground=colors["muted"])
    style.configure(
        "Title.TLabel", background=colors["background"], foreground=colors["text"],
        font=(family, 21, "bold"),
    )
    style.configure(
        "Section.TLabel", background=colors["background"], foreground=colors["text"],
        font=(family, 12, "bold"),
    )
    style.configure(
        "TLabelframe", background=colors["card"], bordercolor=colors["border"],
        relief="solid", borderwidth=1,
    )
    style.configure(
        "TLabelframe.Label", background=colors["background"], foreground=colors["muted"],
        font=(family, 9, "bold"),
    )
    style.configure(
        "TButton", background=colors["surface"], foreground=colors["text"],
        bordercolor=colors["border"], padding=(12, 8), relief="flat",
    )
    style.map(
        "TButton",
        background=[("disabled", colors["surface"]), ("pressed", colors["border"]),
                    ("active", colors["border"])],
        foreground=[("disabled", colors["muted"])],
        bordercolor=[("focus", colors["accent"])],
    )
    style.configure(
        "Accent.TButton", background=colors["accent"], foreground=colors["white"],
        bordercolor=colors["accent"], font=(family, 10, "bold"),
    )
    style.map(
        "Accent.TButton",
        background=[("disabled", colors["border"]), ("pressed", colors["accent_hover"]),
                    ("active", colors["accent_hover"])],
        foreground=[("disabled", colors["muted"])],
        bordercolor=[("focus", colors["text"])],
    )
    style.configure(
        "Secondary.TButton", background=colors["surface"], foreground=colors["accent"],
        bordercolor=colors["border"], font=(family, 10, "bold"),
    )
    style.map(
        "Secondary.TButton",
        background=[("pressed", colors["border"]), ("active", colors["border"])],
        bordercolor=[("focus", colors["accent"])],
    )
    style.configure(
        "TEntry", fieldbackground=colors["surface"], foreground=colors["text"],
        insertcolor=colors["text"], bordercolor=colors["border"], padding=8,
    )
    style.map(
        "TEntry",
        fieldbackground=[("disabled", colors["background"])],
        bordercolor=[("focus", colors["accent"]), ("!focus", colors["border"])],
        foreground=[("disabled", colors["muted"])],
    )
    style.configure(
        "TSpinbox", fieldbackground=colors["surface"], foreground=colors["text"],
        arrowcolor=colors["muted"], bordercolor=colors["border"], padding=6,
    )
    style.map("TSpinbox", bordercolor=[("focus", colors["accent"])])
    style.configure(
        "TCombobox", fieldbackground=colors["surface"], background=colors["surface"],
        foreground=colors["text"], arrowcolor=colors["muted"],
        bordercolor=colors["border"], padding=7,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", colors["surface"]), ("disabled", colors["background"])],
        foreground=[("readonly", colors["text"]), ("disabled", colors["muted"])],
        bordercolor=[("focus", colors["accent"])],
    )
    style.configure(
        "TCheckbutton", background=colors["card"], foreground=colors["text"], padding=4,
    )
    style.map(
        "TCheckbutton",
        background=[("active", colors["card"])],
        foreground=[("disabled", colors["muted"]), ("active", colors["accent"])],
    )
    style.configure(
        "Treeview", background=colors["surface"], fieldbackground=colors["surface"],
        foreground=colors["text"], bordercolor=colors["border"], rowheight=32,
        font=(family, 10),
    )
    style.map(
        "Treeview",
        background=[("selected", colors["accent"])],
        foreground=[("selected", colors["white"])],
    )
    style.configure(
        "Treeview.Heading", background=colors["background"], foreground=colors["muted"],
        font=(family, 9, "bold"), padding=(8, 10), relief="flat",
    )
    style.map("Treeview.Heading", background=[("active", colors["surface"])])
    style.configure(
        "TScrollbar", background=colors["surface"], troughcolor=colors["background"],
        bordercolor=colors["background"], arrowcolor=colors["muted"],
    )
    style.configure(
        "Vertical.TScrollbar", background=colors["surface"],
        troughcolor=colors["background"], bordercolor=colors["background"],
        arrowcolor=colors["muted"],
    )
    style.configure(
        "Horizontal.TScrollbar", background=colors["surface"],
        troughcolor=colors["background"], bordercolor=colors["background"],
        arrowcolor=colors["muted"],
    )
    style.configure("TSeparator", background=colors["border"])
    style.configure(
        "Horizontal.TProgressbar", background=colors["accent"],
        troughcolor=colors["surface"], bordercolor=colors["border"],
        lightcolor=colors["accent"], darkcolor=colors["accent"],
    )
    for name, color in (
        ("Weak", colors["danger"]),
        ("Medium", colors["warning"]),
        ("Strong", colors["success"]),
    ):
        style.configure(
            f"Strength.{name}.Horizontal.TProgressbar",
            background=color, troughcolor=colors["surface"],
            bordercolor=colors["border"], lightcolor=color, darkcolor=color,
        )
    return colors


def create_scrollbar(
    parent: tk.Misc, colors: dict[str, str], orient: str,
    command: Callable[..., object],
) -> tk.Scrollbar:
    """Create a native scrollbar using the application's shared color tokens."""
    return tk.Scrollbar(
        parent,
        orient=orient,
        command=command,
        background=colors["surface"],
        troughcolor=colors["background"],
        activebackground=colors["accent"],
        highlightthickness=0,
        borderwidth=0,
        width=12,
    )
