"""SQLite repository for BMI records.

Security/privacy notes:
- Uses parameterized SQL for all data values.
- Stores data locally only; no network calls.
- BMI data is personal health-related information.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "bmi_records.db"


@dataclass(frozen=True)
class BMIRecord:
    id: int
    user_name: str
    weight_kg: float
    height_m: float
    bmi: float
    category: str
    recorded_at: str


class BMIRepository:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bmi_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_name TEXT NOT NULL COLLATE NOCASE,
                    weight_kg REAL NOT NULL CHECK(weight_kg > 0 AND weight_kg <= 500),
                    height_m REAL NOT NULL CHECK(height_m > 0.3 AND height_m <= 2.8),
                    bmi REAL NOT NULL CHECK(bmi > 0 AND bmi < 200),
                    category TEXT NOT NULL CHECK(category IN ('Underweight', 'Normal', 'Overweight', 'Obese')),
                    recorded_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_bmi_records_user_date
                ON bmi_records(user_name, recorded_at)
                """
            )
            conn.commit()

    def add_record(
        self,
        user_name: str,
        weight_kg: float,
        height_m: float,
        bmi: float,
        category: str,
        recorded_at: str | None = None,
    ) -> BMIRecord:
        timestamp = recorded_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO bmi_records (user_name, weight_kg, height_m, bmi, category, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_name, weight_kg, height_m, bmi, category, timestamp),
            )
            conn.commit()
            row_id = int(cursor.lastrowid)
            row = conn.execute(
                "SELECT * FROM bmi_records WHERE id = ?",
                (row_id,),
            ).fetchone()
        if row is None:
            raise sqlite3.DatabaseError("Record was inserted but could not be read back.")
        return self._row_to_record(row)

    def get_records_for_user(self, user_name: str) -> list[BMIRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM bmi_records
                WHERE user_name = ?
                ORDER BY recorded_at ASC, id ASC
                """,
                (user_name,),
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def list_users(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT user_name
                FROM bmi_records
                GROUP BY user_name
                ORDER BY MAX(recorded_at) DESC, user_name ASC
                """
            ).fetchall()
        return [str(row["user_name"]) for row in rows]

    def count_records(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS count FROM bmi_records").fetchone()
        return int(row["count"]) if row else 0

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> BMIRecord:
        return BMIRecord(
            id=int(row["id"]),
            user_name=str(row["user_name"]),
            weight_kg=float(row["weight_kg"]),
            height_m=float(row["height_m"]),
            bmi=float(row["bmi"]),
            category=str(row["category"]),
            recorded_at=str(row["recorded_at"]),
        )
