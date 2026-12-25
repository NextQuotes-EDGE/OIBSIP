import os
import sqlite3
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.bmi import calculate_bmi, classify_bmi, evaluate_bmi, validate_measurements
from database.repository import BMIRepository


class BMITests(unittest.TestCase):
    def test_bmi_calculation(self):
        self.assertEqual(calculate_bmi(70, 1.75), 22.86)

    def test_bmi_classification_boundaries(self):
        self.assertEqual(classify_bmi(18.49), "Underweight")
        self.assertEqual(classify_bmi(18.5), "Normal")
        self.assertEqual(classify_bmi(24.9), "Normal")
        self.assertEqual(classify_bmi(25.0), "Overweight")
        self.assertEqual(classify_bmi(29.9), "Overweight")
        self.assertEqual(classify_bmi(30.0), "Obese")

    def test_invalid_measurements(self):
        with self.assertRaises(ValueError):
            validate_measurements(0, 1.7)
        with self.assertRaises(ValueError):
            validate_measurements(70, 0)
        with self.assertRaises(ValueError):
            validate_measurements(999, 1.7)
        with self.assertRaises(ValueError):
            evaluate_bmi("", "70", "1.75")
        with self.assertRaises(ValueError):
            evaluate_bmi("Alice", "abc", "1.75")
        with self.assertRaises(ValueError):
            evaluate_bmi("Alice", "70", "-1")

    def test_multi_user_database_operations(self):
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "bmi.db")
            repo = BMIRepository(db)
            repo.add_record("Alice", 60, 1.65, 22.04, "Normal", "2026-01-01T10:00:00+00:00")
            repo.add_record("Bob", 90, 1.80, 27.78, "Overweight", "2026-01-02T10:00:00+00:00")
            repo.add_record("Alice", 61, 1.65, 22.41, "Normal", "2026-02-01T10:00:00+00:00")

            alice = repo.get_records_for_user("Alice")
            bob = repo.get_records_for_user("Bob")
            self.assertEqual(len(alice), 2)
            self.assertEqual(len(bob), 1)
            self.assertEqual(alice[0].user_name, "Alice")
            self.assertEqual(bob[0].user_name, "Bob")
            self.assertEqual(set(repo.list_users()), {"Alice", "Bob"})
            self.assertEqual(repo.count_records(), 3)

    def test_db_constraints_reject_invalid_insert(self):
        with tempfile.TemporaryDirectory() as td:
            repo = BMIRepository(os.path.join(td, "bmi.db"))
            with self.assertRaises(sqlite3.IntegrityError):
                repo.add_record("Alice", -1, 1.7, 22.0, "Normal")
            with self.assertRaises(sqlite3.IntegrityError):
                repo.add_record("Alice", 70, 0, 22.0, "Normal")

    def test_history_filtering_order(self):
        with tempfile.TemporaryDirectory() as td:
            repo = BMIRepository(os.path.join(td, "bmi.db"))
            repo.add_record("Alice", 65, 1.65, 23.88, "Normal", "2026-03-01T00:00:00+00:00")
            repo.add_record("Alice", 64, 1.65, 23.51, "Normal", "2026-01-01T00:00:00+00:00")
            rows = repo.get_records_for_user("Alice")
            self.assertEqual([r.recorded_at for r in rows], [
                "2026-01-01T00:00:00+00:00",
                "2026-03-01T00:00:00+00:00",
            ])


if __name__ == "__main__":
    unittest.main()
