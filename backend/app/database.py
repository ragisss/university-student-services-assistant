"""SQLite persistence for synthetic student service profiles."""

import json
import os
import sqlite3
from pathlib import Path


def _database_path() -> Path:
    return Path(os.getenv("SQLITE_PATH", "app_data/student_services.sqlite3"))


def _ensure_database() -> Path:
    path = _database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS student_profiles (
                student_id TEXT PRIMARY KEY,
                leave_days_available INTEGER NOT NULL CHECK (leave_days_available >= 0),
                classes_attended INTEGER NOT NULL CHECK (classes_attended >= 0),
                classes_held INTEGER NOT NULL CHECK (classes_held > 0),
                attendance_minimum INTEGER NOT NULL CHECK (attendance_minimum BETWEEN 1 AND 100),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CHECK (classes_attended <= classes_held)
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                student_id TEXT NOT NULL,
                question TEXT NOT NULL,
                route TEXT NOT NULL,
                answer TEXT NOT NULL,
                citations_json TEXT NOT NULL
            )"""
        )
    return path


def add_student_profile(profile: dict) -> dict:
    """Insert a synthetic profile. Existing IDs return a conflict to the caller."""
    path = _ensure_database()
    student_id = profile["student_id"].strip().upper()
    try:
        with sqlite3.connect(path) as connection:
            connection.execute(
                """INSERT INTO student_profiles
                   (student_id, leave_days_available, classes_attended, classes_held, attendance_minimum)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    student_id,
                    profile["leave_days_available"],
                    profile["classes_attended"],
                    profile["classes_held"],
                    profile["attendance_minimum"],
                ),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Student record {student_id} already exists.") from exc

    return {**profile, "student_id": student_id}


def get_student_profile(student_id: str) -> dict | None:
    """Return one persisted synthetic profile, if it exists."""
    path = _ensure_database()
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """SELECT student_id, leave_days_available, classes_attended,
                      classes_held, attendance_minimum
               FROM student_profiles WHERE student_id = ?""",
            (student_id.strip().upper(),),
        ).fetchone()
    return dict(row) if row else None


def record_interaction(
    student_id: str,
    question: str,
    route: str,
    answer: str,
    citations: list[dict],
) -> None:
    """Persist a minimal audit row for one assistant response."""
    path = _ensure_database()
    with sqlite3.connect(path) as connection:
        connection.execute(
            """INSERT INTO audit_logs
               (student_id, question, route, answer, citations_json)
               VALUES (?, ?, ?, ?, ?)""",
            (
                student_id.strip().upper(),
                question,
                route,
                answer,
                json.dumps(citations, ensure_ascii=False),
            ),
        )
