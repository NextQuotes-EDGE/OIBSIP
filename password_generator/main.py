"""Secure password generator GUI."""
import secrets
import string
import tkinter as tk
from tkinter import messagebox, ttk

CHARSETS = {
    "Uppercase (A-Z)": string.ascii_uppercase,
    "Lowercase (a-z)": string.ascii_lowercase,
    "Numbers (0-9)": string.digits,
    "Symbols": "!@#$%^&*()-_=+[]{}:,.?/<>",
}
AMBIGUOUS = set("0O1lI")


def generate_password(length: int, selected: list[str], exclude_ambiguous: bool) -> str:
    if not isinstance(length, int) or not 8 <= length <= 256:
        raise ValueError("Length must be between 8 and 256.")
    if len(selected) < 2:
        raise ValueError("Select at least two character types.")

    pools = []
    for name in selected:
        pool = CHARSETS[name]
        if exclude_ambiguous:
            pool = "".join(ch for ch in pool if ch not in AMBIGUOUS)
        if not pool:
            raise ValueError(f"No usable characters remain for {name}.")
        pools.append(pool)

    # Guarantee at least one character from every selected class.
    chars = [secrets.choice(pool) for pool in pools]
    combined = "".join(pools)
    chars.extend(secrets.choice(combined) for _ in range(length - len(chars)))
    # Cryptographically secure Fisher-Yates shuffle.
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)


class PasswordApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Secure Password Generator")
        self.geometry("520x470")
        self.minsize(440, 420)
        self.history = []
        self.length = tk.IntVar(value=20)
        self.exclude = tk.BooleanVar(value=True)
        self.options = {name: tk.BooleanVar(value=i < 3)
                        for i, name in enumerate(CHARSETS)}
        self.password = tk.StringVar()
        self.strength = tk.StringVar(value="Generate a password to assess strength.")
        self._build()

    def _build(self):
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Secure Password Generator",
                  font=("TkDefaultFont", 17, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Length (8–256 characters)").pack(anchor="w", pady=(18, 3))
        ttk.Spinbox(frame, from_=8, to=256, textvariable=self.length, width=8).pack(anchor="w")

        ttk.Label(frame, text="Character types").pack(anchor="w", pady=(15, 4))
        for name, variable in self.options.items():
            ttk.Checkbutton(frame, text=name, variable=variable).pack(anchor="w")
        ttk.Checkbutton(frame, text="Exclude ambiguous characters (0, O, 1, l, I)",
                        variable=self.exclude).pack(anchor="w", pady=8)

        ttk.Button(frame, text="Generate password", command=self.generate).pack(fill="x", pady=(10, 8))
        entry = ttk.Entry(frame, textvariable=self.password, font=("TkFixedFont", 11))
        entry.pack(fill="x", pady=4)
        ttk.Button(frame, text="Copy to clipboard", command=self.copy).pack(fill="x", pady=4)
        ttk.Label(frame, textvariable=self.strength).pack(anchor="w", pady=5)
        ttk.Label(frame, text="Recent session history (last 5)").pack(anchor="w", pady=(12, 3))
        self.history_box = tk.Listbox(frame, height=5, font=("TkFixedFont", 9))
        self.history_box.pack(fill="both", expand=True)

    def generate(self):
        try:
            length = self.length.get()
            selected = [name for name, var in self.options.items() if var.get()]
            value = generate_password(length, selected, self.exclude.get())
        except (ValueError, tk.TclError) as exc:
            messagebox.showerror("Invalid settings", str(exc))
            return
        self.password.set(value)
        self.history.insert(0, value)
        self.history = self.history[:5]
        self.history_box.delete(0, tk.END)
        for item in self.history:
            self.history_box.insert(tk.END, item)
        diversity = len(selected)
        level = "Strong" if length >= 16 and diversity >= 3 else "Medium" if length >= 12 else "Weak"
        self.strength.set(f"Estimated strength: {level} — heuristic only, not a guarantee.")

    def copy(self):
        value = self.password.get()
        if not value:
            messagebox.showinfo("Nothing to copy", "Generate a password first.")
            return
        self.clipboard_clear()
        self.clipboard_append(value)
        self.update()
        messagebox.showinfo("Copied", "Password copied to clipboard.")


if __name__ == "__main__":
    PasswordApp().mainloop()
