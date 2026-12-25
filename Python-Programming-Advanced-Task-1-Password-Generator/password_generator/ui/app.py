"""Tkinter UI for the secure password generator."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from core.generator import (
    MAX_LENGTH,
    MIN_LENGTH,
    PasswordOptions,
    assess_strength,
    generate_password,
)
from shared_ui.theme import apply_theme, create_scrollbar

MAX_HISTORY = 5


class PasswordGeneratorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Secure Password Generator")
        self.geometry("720x900")
        self.minsize(560, 760)
        self.resizable(True, True)
        self.theme_colors = apply_theme(self, "emerald")

        self.length_var = tk.IntVar(value=16)
        self.upper_var = tk.BooleanVar(value=True)
        self.lower_var = tk.BooleanVar(value=True)
        self.numbers_var = tk.BooleanVar(value=True)
        self.symbols_var = tk.BooleanVar(value=False)
        self.exclude_ambiguous_var = tk.BooleanVar(value=False)
        self.password_var = tk.StringVar(value="")
        self.strength_var = tk.StringVar(value="Strength: not generated yet")
        self.status_var = tk.StringVar(
            value="Passwords are generated locally with Python secrets and are not saved."
        )
        self._history: list[str] = []

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=24)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)

        ttk.Label(
            container,
            text="Secure Password Generator",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            container,
            text=(
                "Create a strong, private password in seconds. Generated passwords stay "
                "on this device and are kept only for this session."
            ),
            wraplength=660,
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(6, 20))

        # Options
        options = ttk.LabelFrame(container, text="  Configure your password  ", padding=18)
        options.grid(row=2, column=0, sticky="ew")
        options.columnconfigure(0, weight=1)
        options.columnconfigure(1, weight=1)

        ttk.Label(options, text=f"Password length  ({MIN_LENGTH}–{MAX_LENGTH})", style="Card.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        length_frame = ttk.Frame(options, style="Card.TFrame")
        length_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.length_spin = ttk.Spinbox(
            length_frame,
            from_=MIN_LENGTH,
            to=MAX_LENGTH,
            textvariable=self.length_var,
            width=9,
            font=("TkFixedFont", 12),
        )
        self.length_spin.pack(side="left")
        ttk.Label(length_frame, text="characters", style="CardMuted.TLabel").pack(side="left", padx=(10, 0))

        checks = ttk.Frame(options, style="Card.TFrame")
        checks.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        ttk.Checkbutton(checks, text="Uppercase (A-Z)", variable=self.upper_var).grid(
            row=0, column=0, sticky="w", padx=(0, 18), pady=4
        )
        ttk.Checkbutton(checks, text="Lowercase (a-z)", variable=self.lower_var).grid(
            row=0, column=1, sticky="w", padx=(0, 18), pady=4
        )
        ttk.Checkbutton(checks, text="Numbers (0-9)", variable=self.numbers_var).grid(
            row=1, column=0, sticky="w", padx=(0, 18), pady=4
        )
        ttk.Checkbutton(checks, text="Symbols (!@#...)", variable=self.symbols_var).grid(
            row=1, column=1, sticky="w", padx=(0, 18), pady=4
        )
        ttk.Checkbutton(
            options,
            text="Exclude ambiguous characters (0, O, 1, l, I, |, quotes)",
            variable=self.exclude_ambiguous_var,
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(12, 0))

        # Output
        output = ttk.LabelFrame(container, text="  Your generated password  ", padding=18)
        output.grid(row=3, column=0, sticky="ew", pady=(18, 0))
        output.columnconfigure(0, weight=1)

        ttk.Label(output, text="Ready when you are", style="CardMuted.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        self.password_entry = ttk.Entry(
            output, textvariable=self.password_var, font=("TkFixedFont", 14)
        )
        self.password_entry.grid(row=1, column=0, sticky="ew", ipady=5)

        buttons = ttk.Frame(output, style="Card.TFrame")
        buttons.grid(row=1, column=1, sticky="e", padx=(10, 0))
        ttk.Button(buttons, text="Generate password", style="Accent.TButton", command=self.on_generate).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Copy", style="Secondary.TButton", command=self.on_copy).pack(side="left")

        self.strength_label = ttk.Label(
            output, textvariable=self.strength_var, style="Card.TLabel",
            font=("TkDefaultFont", 10, "bold"),
        )
        self.strength_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(14, 0))
        self.strength_bar = ttk.Progressbar(
            output, orient="horizontal", mode="determinate", maximum=100,
            style="Horizontal.TProgressbar",
        )
        self.strength_bar.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0), ipady=3)
        ttk.Label(
            output,
            text="Strength is a heuristic based on length and diversity, not a formal security guarantee.",
            style="CardMuted.TLabel",
            wraplength=650,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))

        # History
        history = ttk.LabelFrame(
            container, text="  Recent session history  ·  last 5  ", padding=16
        )
        history.grid(row=4, column=0, sticky="nsew", pady=(18, 0))
        history.columnconfigure(0, weight=1)
        history.rowconfigure(0, weight=1)
        container.rowconfigure(4, weight=1)

        self.history_list = tk.Listbox(
            history, height=5, font=("TkFixedFont", 10), bg=self.theme_colors["surface"],
            fg=self.theme_colors["text"], selectbackground=self.theme_colors["accent"],
            selectforeground=self.theme_colors["white"], highlightthickness=1,
            highlightbackground=self.theme_colors["border"],
            highlightcolor=self.theme_colors["accent"], relief="flat",
            activestyle="none", borderwidth=0,
        )
        self.history_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = create_scrollbar(
            history, self.theme_colors, "vertical", self.history_list.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.history_list.configure(yscrollcommand=scrollbar.set)

        ttk.Label(container, textvariable=self.status_var, style="Muted.TLabel").grid(
            row=5, column=0, sticky="w", pady=(12, 0)
        )

    def _selected_options(self) -> PasswordOptions:
        # IntVar.get() can raise TclError for non-integer input.
        length = self.length_var.get()
        return PasswordOptions(
            length=length,
            use_uppercase=self.upper_var.get(),
            use_lowercase=self.lower_var.get(),
            use_numbers=self.numbers_var.get(),
            use_symbols=self.symbols_var.get(),
            exclude_ambiguous=self.exclude_ambiguous_var.get(),
        )

    def on_generate(self) -> None:
        try:
            options = self._selected_options()
            password = generate_password(options)
            assessment = assess_strength(password, len(options.selected_categories()))
        except (tk.TclError, ValueError) as exc:
            messagebox.showerror("Invalid settings", str(exc), parent=self)
            self.status_var.set("Generation failed: invalid settings.")
            return
        except Exception:
            # Do not expose internal details; no passwords involved here.
            messagebox.showerror(
                "Generation error",
                "An unexpected error prevented password generation.",
                parent=self,
            )
            self.status_var.set("Generation failed due to an unexpected error.")
            return

        self.password_var.set(password)
        self.strength_var.set(
            f"Strength: {assessment['label']} (heuristic score {assessment['score']}/{assessment['max_score']})"
        )
        score = 100 * assessment["score"] / assessment["max_score"]
        self.strength_bar.configure(
            value=score,
            style=f"Strength.{assessment['label']}.Horizontal.TProgressbar",
        )
        strength_colors = {
            "Weak": self.theme_colors["danger"],
            "Medium": self.theme_colors["warning"],
            "Strong": self.theme_colors["success"],
        }
        self.strength_label.configure(foreground=strength_colors[assessment["label"]])
        self._add_to_history(password)
        self.status_var.set("Password generated locally. It is not stored on disk.")

    def _add_to_history(self, password: str) -> None:
        self._history.insert(0, password)
        del self._history[MAX_HISTORY:]
        self.history_list.delete(0, tk.END)
        for item in self._history:
            # Show full password in history list for usability; session-only.
            self.history_list.insert(tk.END, item)

    def on_copy(self) -> None:
        password = self.password_var.get()
        if not password:
            messagebox.showinfo("Nothing to copy", "Generate a password first.", parent=self)
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(password)
            self.update_idletasks()  # keep clipboard after window interactions
            self.status_var.set("Password copied to clipboard.")
            messagebox.showinfo("Copied", "Password copied to clipboard.", parent=self)
        except tk.TclError as exc:
            messagebox.showerror(
                "Clipboard error",
                f"Could not access the clipboard: {exc}",
                parent=self,
            )
            self.status_var.set("Clipboard copy failed.")

    def _on_close(self) -> None:
        # Security: clear in-memory history before closing.
        self._history.clear()
        self.history_list.delete(0, tk.END)
        self.password_var.set("")
        try:
            self.clipboard_clear()
        except tk.TclError:
            pass
        self.destroy()


def run() -> None:
    app = PasswordGeneratorApp()
    app.mainloop()
