"""Local BMI tracker with SQLite persistence and optional trend chart."""
import sqlite3
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

DB_PATH = Path(__file__).parent / "data" / "bmi_records.db"


def classify_bmi(value: float) -> str:
    if value < 18.5:
        return "Underweight"
    if value < 25:
        return "Normal"
    if value < 30:
        return "Overweight"
    return "Obese"


class BMIStore:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bmi_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_name TEXT NOT NULL,
                    weight_kg REAL NOT NULL CHECK(weight_kg > 0),
                    height_m REAL NOT NULL CHECK(height_m > 0),
                    bmi REAL NOT NULL CHECK(bmi > 0),
                    category TEXT NOT NULL,
                    recorded_at TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_bmi_user_date ON bmi_records(user_name, recorded_at)")

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def save(self, name, weight, height):
        bmi = weight / (height * height)
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO bmi_records(user_name, weight_kg, height_m, bmi, category, recorded_at) VALUES (?, ?, ?, ?, ?, ?)",
                (name, weight, height, bmi, classify_bmi(bmi), datetime.now().isoformat(timespec="seconds"))
            )
        return bmi, classify_bmi(bmi)

    def history(self, name):
        with self.connect() as conn:
            return conn.execute(
                "SELECT recorded_at, bmi, category FROM bmi_records WHERE user_name=? ORDER BY recorded_at",
                (name,)
            ).fetchall()


class BMIApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BMI Tracker")
        self.geometry("570x500")
        self.store = BMIStore()
        self._build()

    def _build(self):
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="BMI Calculator & Tracker", font=("TkDefaultFont", 17, "bold")).pack(anchor="w")
        self.name = tk.StringVar()
        self.weight = tk.StringVar()
        self.height = tk.StringVar()
        for label, variable in (("User name", self.name), ("Weight (kg)", self.weight), ("Height (m)", self.height)):
            ttk.Label(frame, text=label).pack(anchor="w", pady=(12, 2))
            ttk.Entry(frame, textvariable=variable).pack(fill="x")
        ttk.Button(frame, text="Calculate and save", command=self.calculate).pack(fill="x", pady=15)
        self.result = tk.StringVar(value="Enter valid measurements to calculate BMI.")
        ttk.Label(frame, textvariable=self.result, font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        ttk.Button(frame, text="View BMI history / chart", command=self.show_history).pack(fill="x", pady=12)
        ttk.Label(frame, text="BMI categories: Underweight <18.5 | Normal 18.5–24.9 | Overweight 25–29.9 | Obese ≥30",
                  wraplength=520).pack(anchor="w", pady=8)

    def calculate(self):
        name = self.name.get().strip()
        try:
            weight, height = float(self.weight.get()), float(self.height.get())
            if not name or len(name) > 80:
                raise ValueError("Enter a name (maximum 80 characters).")
            if not (0 < weight <= 500):
                raise ValueError("Weight must be greater than 0 and no more than 500 kg.")
            if not (0.3 <= height <= 2.8):
                raise ValueError("Height must be between 0.3 m and 2.8 m.")
            bmi, category = self.store.save(name, weight, height)
            self.result.set(f"BMI: {bmi:.2f} — {category}")
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
        except sqlite3.Error:
            messagebox.showerror("Storage error", "Could not save the record. Check database permissions and available disk space.")

    def show_history(self):
        name = self.name.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Enter a user name first.")
            return
        try:
            rows = self.store.history(name)
        except sqlite3.Error:
            messagebox.showerror("Database error", "Could not read BMI history.")
            return
        if not rows:
            messagebox.showinfo("No records", "No BMI records found for this user.")
            return
        win = tk.Toplevel(self)
        win.title(f"BMI history — {name}")
        tree = ttk.Treeview(win, columns=("date", "bmi", "category"), show="headings")
        for col, title in (("date", "Recorded at"), ("bmi", "BMI"), ("category", "Category")):
            tree.heading(col, text=title)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        for date, bmi, category in rows:
            tree.insert("", tk.END, values=(date, f"{bmi:.2f}", category))
        try:
            import matplotlib.pyplot as plt
            dates = [row[0][:10] for row in rows]
            values = [row[1] for row in rows]
            plt.figure("BMI trend")
            plt.plot(dates, values, marker="o")
            plt.title(f"BMI trend — {name}")
            plt.xlabel("Date")
            plt.ylabel("BMI")
            plt.xticks(rotation=35)
            plt.tight_layout()
            plt.show()
        except ImportError:
            ttk.Label(win, text="Install matplotlib to enable trend charts: pip install matplotlib").pack(pady=8)


if __name__ == "__main__":
    BMIApp().mainloop()
