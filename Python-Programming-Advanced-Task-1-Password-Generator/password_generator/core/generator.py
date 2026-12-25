"""Cryptographically secure password generation and strength estimation.

Security notes:
- Uses Python's ``secrets`` module for randomness. ``random`` is never used.
- Generated passwords are not logged or persisted by this module.
"""
from __future__ import annotations

import secrets
import string
from dataclasses import dataclass

MIN_LENGTH = 8
MAX_LENGTH = 256
MIN_CATEGORIES = 2

# Ambiguous characters excluded when the option is enabled.
AMBIGUOUS_CHARACTERS = frozenset("0O1lI|`'\"")

CHARSETS: dict[str, str] = {
    "uppercase": string.ascii_uppercase,
    "lowercase": string.ascii_lowercase,
    "numbers": string.digits,
    "symbols": "!@#$%^&*()-_=+[]{}:,.?/<>~",
}


@dataclass(frozen=True)
class PasswordOptions:
    length: int
    use_uppercase: bool
    use_lowercase: bool
    use_numbers: bool
    use_symbols: bool
    exclude_ambiguous: bool = False

    def selected_categories(self) -> list[str]:
        selected = []
        if self.use_uppercase:
            selected.append("uppercase")
        if self.use_lowercase:
            selected.append("lowercase")
        if self.use_numbers:
            selected.append("numbers")
        if self.use_symbols:
            selected.append("symbols")
        return selected


def _filtered_charset(name: str, exclude_ambiguous: bool) -> str:
    charset = CHARSETS[name]
    if not exclude_ambiguous:
        return charset
    return "".join(ch for ch in charset if ch not in AMBIGUOUS_CHARACTERS)


def validate_options(options: PasswordOptions) -> list[str]:
    """Validate options and return the selected category names."""
    if not isinstance(options.length, int):
        raise ValueError("Password length must be a whole number.")
    if options.length < MIN_LENGTH or options.length > MAX_LENGTH:
        raise ValueError(
            f"Password length must be between {MIN_LENGTH} and {MAX_LENGTH} characters."
        )

    selected = options.selected_categories()
    if len(selected) < MIN_CATEGORIES:
        raise ValueError(
            f"Select at least {MIN_CATEGORIES} character categories."
        )

    for name in selected:
        pool = _filtered_charset(name, options.exclude_ambiguous)
        if not pool:
            raise ValueError(
                f"No usable characters remain for '{name}' after excluding ambiguous characters."
            )

    if options.length < len(selected):
        # Defensive: cannot satisfy "at least one from each selected category".
        raise ValueError(
            "Password length is too short for the number of selected categories."
        )
    return selected


def generate_password(options: PasswordOptions) -> str:
    """Generate a password using cryptographically secure randomness.

    The result always contains at least one character from every selected
    category. Characters are shuffled with a Fisher-Yates shuffle driven by
    ``secrets.randbelow``.
    """
    selected = validate_options(options)
    pools = [_filtered_charset(name, options.exclude_ambiguous) for name in selected]

    # Guarantee at least one character from each selected category.
    chars = [secrets.choice(pool) for pool in pools]
    combined = "".join(pools)
    chars.extend(secrets.choice(combined) for _ in range(options.length - len(chars)))

    # Cryptographically secure Fisher-Yates shuffle.
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)


def assess_strength(password: str, category_count: int) -> dict[str, object]:
    """Return a heuristic strength assessment.

    This is intentionally documented as a heuristic, not a formal security
    guarantee. Real password strength depends on unpredictability, storage,
    reuse, and attacker model.
    """
    length = len(password)
    score = 0
    if length >= 8:
        score += 1
    if length >= 12:
        score += 1
    if length >= 16:
        score += 1
    if length >= 20:
        score += 1
    if category_count >= 2:
        score += 1
    if category_count >= 3:
        score += 1
    if category_count == 4:
        score += 1

    if score <= 2:
        label = "Weak"
    elif score <= 4:
        label = "Medium"
    else:
        label = "Strong"

    return {
        "label": label,
        "score": score,
        "max_score": 7,
        "heuristic": True,
        "note": "Heuristic estimate only; not a formal security guarantee.",
    }
