"""
Author: Barry Boyce Jr.
Date Created: 2026-08-26
Purpose: Follow-up email generation — builds a follow-up email from a
job's saved info and shows it in an editable popup with copy/save actions.
"""

import tkinter as tk
from tkinter import filedialog, simpledialog
from tkinter.scrolledtext import ScrolledText
from datetime import date


class FollowUpEmailWindow(tk.Toplevel):
    """Popup showing a generated follow-up email, editable before copying/saving."""

    def __init__(self, parent, email_text):
        super().__init__(parent)
        self.title("Follow-Up Email")
        self.geometry("600x450")
        self.transient(parent)

        self.text = ScrolledText(self, wrap="word", height=20)
        self.text.pack(fill="both", expand=True, padx=10, pady=10)
        self.text.insert("1.0", email_text)

        btn_frame = tk.Frame(self)
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))
        tk.Button(btn_frame, text="Copy to Clipboard", command=self.copy).pack(side="left")
        tk.Button(btn_frame, text="Save As File...", command=self.save_as).pack(side="left", padx=6)
        tk.Button(btn_frame, text="Close", command=self.destroy).pack(side="right")

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.text.get("1.0", "end-1c"))

    def save_as(self):
        content = self.text.get("1.0", "end-1c")
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile="Follow-Up Email.txt",
            filetypes=[("Text file", "*.txt"), ("All files", "*.*")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)


def build_followup_email(company, role, date_applied, manager_name):
    """Fill the follow-up template from a job's info. Omits the applied date unless it's been 7+ days."""
    manager_name = (manager_name or "").strip()
    greeting_name = manager_name if manager_name else f"{company} Team"

    try:
        applied_date = date.fromisoformat(date_applied)
        days_since_applied = (date.today() - applied_date).days
    except ValueError:
        days_since_applied = None

    if days_since_applied is not None and days_since_applied >= 7:
        position_clause = f"the {role} position, submitted on {applied_date.strftime('%B %d, %Y')}"
    else:
        position_clause = f"the {role} position"

    return (
        f"Subject: Follow-Up on {role} Application\n\n"
        f"Hello {greeting_name},\n\n"
        f"I'm reaching out to follow up on my application for {position_clause}. "
        f"I'm very interested in the opportunity and wanted "
        f"to see if there have been any updates regarding the hiring process.\n\n"
        f"I appreciate your time and consideration, and I look forward to hearing from you.\n\n"
        f"Best,\nBarry Boyce Jr."
    )


def show_followup_email(parent, conn, job_id):
    """Look up a job by id, prompt for the hiring manager's name, and open the generated email."""
    row = conn.execute(
        "SELECT company, role, date_applied FROM jobs WHERE id = ?", (job_id,)
    ).fetchone()
    company, role, date_applied = row

    manager_name = simpledialog.askstring(
        "Hiring Manager",
        "Hiring manager's name (leave blank to address the company instead):",
        parent=parent,
    )

    email_text = build_followup_email(company, role, date_applied, manager_name)
    FollowUpEmailWindow(parent, email_text)
