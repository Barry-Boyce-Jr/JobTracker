"""
Author: Barry Boyce Jr.
Date Created: 2026-08-14
Purpose: Database layer for the Job Search Tracker — owns the SQLite
schema, the shared constants other modules need, and get/set helpers
for the generic key-value settings table (used for CV templates and
saved UI preferences like column visibility).
"""

import os
import sqlite3
from datetime import date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.db")
STATUSES = ["Saved", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"]
REJECTED_STATUS = "Rejected"
COMPANY_SLOT = "{{COMPANY}}"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL,
            date_applied TEXT NOT NULL,
            link TEXT,
            phone TEXT,
            follow_ups INTEGER NOT NULL DEFAULT 0,
            last_followup_date TEXT,
            frozen_days_since_applied INTEGER,
            frozen_days_since_last_followup INTEGER
        )
        """
    )
    existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(jobs)")}
    if "phone" not in existing_columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN phone TEXT")
    if "follow_ups" not in existing_columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN follow_ups INTEGER NOT NULL DEFAULT 0")
    if "last_followup_date" not in existing_columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN last_followup_date TEXT")
    if "frozen_days_since_applied" not in existing_columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN frozen_days_since_applied INTEGER")
    if "frozen_days_since_last_followup" not in existing_columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN frozen_days_since_last_followup INTEGER")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cv_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            content TEXT NOT NULL DEFAULT ''
        )
        """
    )

    # Migrate the old single-template setting (if any) into the new table.
    legacy = conn.execute("SELECT value FROM settings WHERE key = 'cv_template'").fetchone()
    if legacy and legacy[0].strip():
        template_count = conn.execute("SELECT COUNT(*) FROM cv_templates").fetchone()[0]
        if template_count == 0:
            conn.execute("INSERT INTO cv_templates (name, content) VALUES (?, ?)", ("Default", legacy[0]))

    # Freeze any job that was already Rejected before the freeze feature
    # existed — otherwise its counters have no snapshot and show blank.
    unfrozen_rejected = conn.execute(
        "SELECT id, date_applied, last_followup_date FROM jobs "
        "WHERE status = ? AND frozen_days_since_applied IS NULL",
        (REJECTED_STATUS,),
    ).fetchall()
    for job_id, date_applied, last_followup_date in unfrozen_rejected:
        try:
            frozen_applied = (date.today() - date.fromisoformat(date_applied)).days
        except (ValueError, TypeError):
            frozen_applied = None
        frozen_followup = None
        if last_followup_date:
            try:
                frozen_followup = (date.today() - date.fromisoformat(last_followup_date)).days
            except ValueError:
                frozen_followup = None
        conn.execute(
            "UPDATE jobs SET frozen_days_since_applied = ?, frozen_days_since_last_followup = ? WHERE id = ?",
            (frozen_applied, frozen_followup, job_id),
        )

    conn.commit()
    return conn


def get_setting(conn, key, default=None):
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(conn, key, value):
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
