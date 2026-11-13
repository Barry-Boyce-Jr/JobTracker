# Job Search Tracker

A simple local desktop app for tracking job applications and generating
per-company CVs from a reusable template — no internet connection, no
external services, no account required. All data stays on your machine.

## Features

**Job Applications tab**
- Track company, role, status, date applied, link to the posting, phone
  number (optional, free text), and number of follow-ups sent
- Statuses: Saved, Applied, Interview, Offer, Rejected, Withdrawn
- Filter by status and search by company/role
- Add, edit, and delete entries from a table view
- A small red/green square before the Company column marks whether a
  row is Rejected, so rejected applications are easy to spot in the
  "All" status view
- Days Since Applied and Days Since Last Follow-Up are calculated
  automatically and shown as columns — nothing to type in for either.
  Setting a job's status to **Rejected** pauses both counters at
  whatever they read at that moment; changing the status away from
  Rejected clears the pause and both go back to showing the real
  elapsed time since the actual dates (not a resumed count)
- Generate a follow-up email for the selected job in one click — fills
  in the role and (once it's been 7+ days since applying) the date
  applied automatically; prompts for a hiring manager's name and falls
  back to addressing the company if left blank. Generating the email is
  just a draft — it doesn't affect the tracked follow-up count or date
- Raising the Follow-ups number in the Edit dialog is what actually
  logs a follow-up: it stamps today's date as the last follow-up date.
  Lowering it, or leaving it unchanged, never touches that date
- **Reset Follow-Up Date** clears the last follow-up date for the
  selected job back to none (the Follow-ups count itself is untouched)
- **Clear All Jobs** deletes every job from the app and the database,
  after a confirmation prompt. It can't be undone
- **Columns...** lets you show/hide any table column (e.g. hide Link or
  Days Since Applied if you don't need them). Your choices are saved
  and remembered the next time you open the app

**CV Changer tab**
- Write a CV template once, with `{{COMPANY}}` marking where the company
  name should go
- Save multiple named templates, and edit, rename, or delete them
- Generate a company-specific version of a template in one click
- Copy the result to the clipboard or save it as a `.txt` file
- **Clear All Templates** deletes every saved template from the app and
  the database, after a confirmation prompt. It can't be undone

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
| `followup.py` | Follow-up email generation: builds the email text and its popup window |
| `cv_tab.py` | CV Changer tab: template list, editor, and generator |
| `jobs.db` | SQLite database file (created automatically on first run) |

## Data storage

Everything is stored locally in `jobs.db`, a SQLite database file created
next to the scripts the first time the app runs. There is no cloud sync
and nothing leaves your machine. This file is excluded from git via
`.gitignore` since it holds your personal job search data.
