"""Tkinter desktop UI for the BMI tracker."""
from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from charts.plot import render_bmi_trend
from core.bmi import evaluate_bmi
from database.repository import BMIRepository
from shared_ui.theme import apply_theme, create_scrollbar


class BMIApp(tk.Tk):
    def __init__(self, repository: BMIRepository | None = None) -> None:
        super().__init__()
        self.title("BMI Calculator & Health Record Tracker")
        self.geometry("1120x900")
        self.minsize(860, 740)
        self.theme_colors = apply_theme(self, "health")

        self.repository = repository or BMIRepository()
        self.name_var = tk.StringVar()
        self.weight_var = tk.StringVar()
        self.height_var = tk.StringVar()
        self.result_var = tk.StringVar(value="Enter your details and click Calculate & Save.")
        self.category_var = tk.StringVar(value="Category: -")
        self.status_var = tk.StringVar(value="Records are stored locally in a SQLite database.")

        self._build_ui()
        self._refresh_users()

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=24)
        root.pack(fill="both", expand=True)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(2, weight=1)

        ttk.Label(root, text="Your health dashboard", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(
            root,
            text="Track your measurements over time. BMI is a screening metric, not a medical diagnosis.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 20))

        # Left: form
        form = ttk.LabelFrame(root, text="  Calculate BMI  ", padding=18)
        form.grid(row=2, column=0, sticky="nsw", padx=(0, 18))
        for i, (label, var) in enumerate(
            [("User name", self.name_var), ("Weight (kg)", self.weight_var), ("Height (m)", self.height_var)]
        ):
            ttk.Label(form, text=label, style="CardMuted.TLabel").grid(
                row=i * 2, column=0, columnspan=2, sticky="w", pady=(8, 4)
            )
            ttk.Entry(form, textvariable=var, width=30).grid(
                row=i * 2 + 1, column=0, columnspan=2, sticky="ew", ipady=3
            )

        ttk.Button(form, text="Calculate & Save", style="Accent.TButton", command=self.on_calculate).grid(
            row=6, column=0, columnspan=2, sticky="ew", pady=(18, 8)
        )
        ttk.Button(form, text="Load History", command=self.on_load_history).grid(
            row=7, column=0, columnspan=2, sticky="ew", pady=3
        )
        ttk.Button(form, text="Show Trend Chart", command=self.on_show_chart).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=3
        )
        ttk.Button(form, text="Clear Form", command=self.on_clear).grid(
            row=9, column=0, columnspan=2, sticky="ew", pady=(3, 10)
        )

        ttk.Label(form, text="Latest result", style="CardMuted.TLabel").grid(
            row=10, column=0, columnspan=2, sticky="w", pady=(12, 2)
        )
        self.result_label = ttk.Label(
            form, textvariable=self.result_var, style="Card.TLabel",
            font=("TkDefaultFont", 21, "bold"), wraplength=280,
        )
        self.result_label.grid(row=11, column=0, columnspan=2, sticky="w", pady=(2, 6))
        self.category_label = tk.Label(
            form, textvariable=self.category_var, anchor="w", padx=12, pady=9,
            relief="flat", font=("TkDefaultFont", 10, "bold"),
        )
        self.category_label.grid(row=12, column=0, columnspan=2, sticky="ew", pady=(2, 10))
        self._set_category_color(None)

        ttk.Label(form, text="Categories: Underweight < 18.5 | Normal 18.5-24.9 | Overweight 25-29.9 | Obese >= 30",
                  wraplength=280, style="CardMuted.TLabel").grid(
                      row=13, column=0, columnspan=2, sticky="w", pady=(8, 0)
                  )

        # Right: history
        right = ttk.LabelFrame(root, text="  Measurement history  ", padding=18)
        right.grid(row=2, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        user_row = ttk.Frame(right)
        user_row.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        user_row.columnconfigure(1, weight=1)
        ttk.Label(user_row, text="Selected user:", style="CardMuted.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.user_combo = ttk.Combobox(user_row, state="readonly", width=30)
        self.user_combo.grid(row=0, column=1, sticky="ew", padx=(10, 12))
        self.user_combo.bind("<<ComboboxSelected>>", lambda _e: self.on_load_history())
        ttk.Button(user_row, text="Refresh users", command=self._refresh_users).grid(
            row=0, column=2, sticky="e"
        )

        columns = ("date", "weight", "height", "bmi", "category")
        self.tree = ttk.Treeview(right, columns=columns, show="headings", height=16)
        headings = [("date", "Recorded (UTC)"), ("weight", "Weight (kg)"), ("height", "Height (m)"),
                    ("bmi", "BMI"), ("category", "Category")]
        for col, text in headings:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=120 if col != "date" else 180, anchor="center")
        self.tree.grid(row=1, column=0, sticky="nsew")
        scroll = create_scrollbar(right, self.theme_colors, "vertical", self.tree.yview)
        scroll.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        for category, foreground, background in (
            ("Underweight", self.theme_colors["bmi_underweight"], self.theme_colors["bmi_underweight_bg"]),
            ("Normal", self.theme_colors["bmi_normal"], self.theme_colors["bmi_normal_bg"]),
            ("Overweight", self.theme_colors["bmi_overweight_text"], self.theme_colors["bmi_overweight_bg"]),
            ("Obese", self.theme_colors["bmi_obese"], self.theme_colors["bmi_obese_bg"]),
        ):
            self.tree.tag_configure(category, foreground=foreground, background=background)

        ttk.Label(root, textvariable=self.status_var, style="Muted.TLabel").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(14, 0)
        )

    def _set_category_color(self, category: str | None) -> None:
        colors = {
            "Underweight": (self.theme_colors["bmi_underweight"], self.theme_colors["bmi_underweight_bg"]),
            "Normal": (self.theme_colors["bmi_normal"], self.theme_colors["bmi_normal_bg"]),
            "Overweight": (self.theme_colors["bmi_overweight_text"], self.theme_colors["bmi_overweight_bg"]),
            "Obese": (self.theme_colors["bmi_obese"], self.theme_colors["bmi_obese_bg"]),
        }
        foreground, background = colors.get(
            category or "", (self.theme_colors["muted"], self.theme_colors["surface"])
        )
        self.category_label.configure(foreground=foreground, background=background)

    def _refresh_users(self) -> None:
        try:
            users = self.repository.list_users()
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", f"Could not load users: {exc}", parent=self)
            return
        self.user_combo["values"] = users
        if users and not self.user_combo.get():
            self.user_combo.set(users[0])

    def on_calculate(self) -> None:
        try:
            name, weight, height, result = evaluate_bmi(
                self.name_var.get(), self.weight_var.get(), self.height_var.get()
            )
            record = self.repository.add_record(name, weight, height, result.bmi, result.category)
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc), parent=self)
            self.status_var.set("Input validation failed; no record was saved.")
            return
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", f"Could not save record: {exc}", parent=self)
            self.status_var.set("Database error; record was not saved.")
            return

        self.result_var.set(f"BMI: {record.bmi:.2f}")
        self.category_var.set(f"Category: {record.category}")
        self._set_category_color(record.category)
        self.status_var.set(f"Saved record for {record.user_name} at {record.recorded_at}.")
        self._refresh_users()
        self.user_combo.set(record.user_name)
        self.on_load_history()

    def _selected_user(self) -> str:
        return self.user_combo.get().strip() or self.name_var.get().strip()

    def on_load_history(self) -> None:
        name = self._selected_user()
        if not name:
            messagebox.showinfo("Select user", "Enter or select a user name first.", parent=self)
            return
        try:
            records = self.repository.get_records_for_user(name)
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", f"Could not load history: {exc}", parent=self)
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        for r in records:
            self.tree.insert(
                "", "end",
                values=(r.recorded_at[:16].replace("T", " "), f"{r.weight_kg:.2f}", f"{r.height_m:.2f}",
                        f"{r.bmi:.2f}", r.category),
                tags=(r.category,),
            )
        self.status_var.set(f"Loaded {len(records)} record(s) for {name}." if records else f"No records found for {name}.")

    def on_show_chart(self) -> None:
        name = self._selected_user()
        if not name:
            messagebox.showinfo("Select user", "Enter or select a user name first.", parent=self)
            return
        try:
            records = self.repository.get_records_for_user(name)
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", f"Could not load history: {exc}", parent=self)
            return
        if not records:
            messagebox.showinfo("No data", f"No records found for {name}.", parent=self)
            return
        try:
            render_bmi_trend(records, name)
        except ImportError:
            messagebox.showerror(
                "Matplotlib not installed",
                "Matplotlib is required for charts. Install dependencies with:\n\npip install -r requirements.txt",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Chart error", f"Could not render chart: {exc}", parent=self)

    def on_clear(self) -> None:
        self.name_var.set("")
        self.weight_var.set("")
        self.height_var.set("")
        self.result_var.set("Enter your details and click Calculate & Save.")
        self.category_var.set("Category: -")
        self._set_category_color(None)
        self.status_var.set("Form cleared.")


def run() -> None:
    app = BMIApp()
    app.mainloop()
