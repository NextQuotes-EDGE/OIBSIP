import os
import sys
import unittest

# Allow running from the password_generator project root.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.generator import (
    AMBIGUOUS_CHARACTERS,
    MAX_LENGTH,
    MIN_LENGTH,
    PasswordOptions,
    assess_strength,
    generate_password,
    validate_options,
)


class PasswordGeneratorTests(unittest.TestCase):
    def test_minimum_length(self):
        password = generate_password(PasswordOptions(8, True, True, False, False))
        self.assertEqual(len(password), 8)

    def test_maximum_length(self):
        password = generate_password(PasswordOptions(256, True, True, True, True))
        self.assertEqual(len(password), 256)

    def test_invalid_length_too_short(self):
        with self.assertRaises(ValueError):
            generate_password(PasswordOptions(7, True, True, False, False))

    def test_invalid_length_too_long(self):
        with self.assertRaises(ValueError):
            generate_password(PasswordOptions(257, True, True, False, False))

    def test_invalid_length_type(self):
        with self.assertRaises(ValueError):
            validate_options(PasswordOptions("12", True, True, False, False))  # type: ignore[arg-type]

    def test_requires_two_categories(self):
        with self.assertRaises(ValueError):
            generate_password(PasswordOptions(12, True, False, False, False))

    def test_category_guarantees_all_selected(self):
        opts = PasswordOptions(16, True, True, True, True)
        password = generate_password(opts)
        self.assertTrue(any(c.isupper() for c in password))
        self.assertTrue(any(c.islower() for c in password))
        self.assertTrue(any(c.isdigit() for c in password))
        self.assertTrue(any(not c.isalnum() for c in password))

    def test_ambiguous_exclusion(self):
        opts = PasswordOptions(64, True, True, True, False, exclude_ambiguous=True)
        for _ in range(20):
            password = generate_password(opts)
            self.assertTrue(all(c not in AMBIGUOUS_CHARACTERS for c in password))

    def test_ambiguous_exclusion_applies_to_selected_pools(self):
        # Numbers only + exclude ambiguous would remove 0 and 1, leaving 2-9.
        opts = PasswordOptions(32, False, False, True, True, exclude_ambiguous=True)
        password = generate_password(opts)
        self.assertTrue(all(c not in {"0", "1"} for c in password))

    def test_generation_is_not_constant(self):
        opts = PasswordOptions(24, True, True, True, True)
        passwords = {generate_password(opts) for _ in range(10)}
        # Extremely unlikely to be all identical with secure randomness.
        self.assertGreater(len(passwords), 1)

    def test_strength_heuristic(self):
        weak = assess_strength("abc", 1)
        medium = assess_strength("Abcdefghijk1", 3)
        strong = assess_strength("Abcdefghijk1!2345", 4)
        self.assertEqual(weak["label"], "Weak")
        self.assertEqual(medium["label"], "Medium")
        self.assertEqual(strong["label"], "Strong")
        self.assertTrue(weak["heuristic"])


if __name__ == "__main__":
    unittest.main()
