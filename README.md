# Job Search Tracker

A simple local desktop app for tracking job applications and generating
per-company CVs from a reusable template — no internet connection, no
external services, no account required. All data stays on your machine.

## Features

**Job Applications tab**
- Track company, role, status, date applied, link to the posting, and
  number of follow-ups sent
- Statuses: Saved, Applied, Interview, Offer, Rejected, Withdrawn
- Filter by status and search by company/role
- Add, edit, and delete entries from a table view

**CV Changer tab**
- Write a CV template once, with `{{COMPANY}}` marking where the company
  name should go
- Save multiple named templates, and edit, rename, or delete them
- Generate a company-specific version of a template in one click
- Copy the result to the clipboard or save it as a `.txt` file

## Requirements

- Python 3 (standard library only — no packages to install)

## Running it

```bash
python main.py
```

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Entry point — builds the main window and the two tabs |
| `db.py` | SQLite schema, connection setup, and shared constants |
| `job_tab.py` | Job Applications tab: add/edit dialog, table, filters |
| `cv_tab.py` | CV Changer tab: template list, editor, and generator |
| `jobs.db` | SQLite database file (created automatically on first run) |

## Data storage

Everything is stored locally in `jobs.db`, a SQLite database file created
next to the scripts the first time the app runs. There is no cloud sync
and nothing leaves your machine. This file is excluded from git via
`.gitignore` since it holds your personal job search data.
