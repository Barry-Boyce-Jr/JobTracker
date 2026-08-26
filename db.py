"""
Author: Barry Boyce Jr.
Date Created: 2026-08-14
Purpose: Database layer for the Job Search Tracker — owns the SQLite
schema and the shared constants other modules need.
"""

import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.db")
STATUSES = ["Saved", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"]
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
            follow_ups INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(jobs)")}
    if "follow_ups" not in existing_columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN follow_ups INTEGER NOT NULL DEFAULT 0")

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
    conn.commit()
    return conn
