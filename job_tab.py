"""
Author: Barry Boyce Jr.
Date Created: 2026-08-14
Purpose: Job Applications tab — the dialog for adding/editing a job, and
the table/filter/action-bar UI that lists them.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from db import STATUSES
from followup import show_followup_email


class JobEditor(tk.Toplevel):
    """Modal dialog for adding or editing a job entry."""

    def __init__(self, parent, title, job=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.result = None
        self.transient(parent)
        self.grab_set()

        job = job or {}

        labels = ["Company", "Role", "Status", "Date Applied (YYYY-MM-DD)", "Link", "Follow-ups"]

        row = 0
        for label in labels:
            tk.Label(self, text=label).grid(row=row, column=0, sticky="e", padx=8, pady=6)
            row += 1

        row = 0
        self.company_var = tk.StringVar(value=job.get("company", ""))
        tk.Entry(self, textvariable=self.company_var, width=35).grid(row=row, column=1, padx=8, pady=6)
        row += 1

        self.role_var = tk.StringVar(value=job.get("role", ""))
        tk.Entry(self, textvariable=self.role_var, width=35).grid(row=row, column=1, padx=8, pady=6)
        row += 1

        self.status_var = tk.StringVar(value=job.get("status", STATUSES[0]))
        ttk.Combobox(
            self, textvariable=self.status_var, values=STATUSES, state="readonly", width=32
        ).grid(row=row, column=1, padx=8, pady=6)
        row += 1

        self.date_var = tk.StringVar(value=job.get("date_applied", date.today().isoformat()))
        tk.Entry(self, textvariable=self.date_var, width=35).grid(row=row, column=1, padx=8, pady=6)
        row += 1

        self.link_var = tk.StringVar(value=job.get("link", ""))
        tk.Entry(self, textvariable=self.link_var, width=35).grid(row=row, column=1, padx=8, pady=6)
        row += 1

        self.follow_ups_var = tk.StringVar(value=str(job.get("follow_ups", 0)))
        tk.Spinbox(self, from_=0, to=999, textvariable=self.follow_ups_var, width=33).grid(
            row=row, column=1, padx=8, pady=6
        )
        row += 1

        btn_frame = tk.Frame(self)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=10)
        tk.Button(btn_frame, text="Save", width=10, command=self.on_save).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", width=10, command=self.destroy).pack(side="left", padx=5)

        self.bind("<Return>", lambda e: self.on_save())
        self.bind("<Escape>", lambda e: self.destroy())

    def on_save(self):
        company = self.company_var.get().strip()
        role = self.role_var.get().strip()
        status = self.status_var.get().strip()
        date_applied = self.date_var.get().strip()
        link = self.link_var.get().strip()

        if not company or not role:
            messagebox.showerror("Missing info", "Company and Role are required.", parent=self)
            return

        try:
            date.fromisoformat(date_applied)
        except ValueError:
            messagebox.showerror("Invalid date", "Date Applied must be in YYYY-MM-DD format.", parent=self)
            return

        try:
            follow_ups = int(self.follow_ups_var.get().strip())
            if follow_ups < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid follow-ups", "Follow-ups must be a whole number (0 or more).", parent=self)
            return

        self.result = {
            "company": company,
            "role": role,
            "status": status,
            "date_applied": date_applied,
            "link": link,
            "follow_ups": follow_ups,
        }
        self.destroy()


class JobsTab(tk.Frame):
    """The 'Job Applications' tab: filter bar, table, and add/edit/delete actions."""

    def __init__(self, parent, conn):
        super().__init__(parent)
        self.conn = conn

        self._build_filter_bar()
        self._build_table()
        self._build_action_bar()

        self.refresh()

    def _build_filter_bar(self):
        bar = tk.Frame(self)
        bar.pack(fill="x", padx=10, pady=8)

        tk.Label(bar, text="Status:").pack(side="left")
        self.status_filter = tk.StringVar(value="All")
        ttk.Combobox(
            bar,
            textvariable=self.status_filter,
            values=["All"] + STATUSES,
            state="readonly",
            width=15,
        ).pack(side="left", padx=(4, 16))
        self.status_filter.trace_add("write", lambda *args: self.refresh())

        tk.Label(bar, text="Search:").pack(side="left")
        self.search_var = tk.StringVar()
        tk.Entry(bar, textvariable=self.search_var, width=30).pack(side="left", padx=4)
        self.search_var.trace_add("write", lambda *args: self.refresh())

        tk.Button(bar, text="Refresh", command=self.refresh).pack(side="right")

    def _build_table(self):
        columns = ("company", "role", "status", "date_applied", "link", "follow_ups")
        headings = {
            "company": "Company",
            "role": "Role",
            "status": "Status",
            "date_applied": "Date Applied",
            "link": "Link",
            "follow_ups": "Follow-ups",
        }

        table_frame = tk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        column_widths = {"link": 220, "follow_ups": 80}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=column_widths.get(col, 150), anchor="w")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda e: self.edit_selected())

    def _build_action_bar(self):
        bar = tk.Frame(self)
        bar.pack(fill="x", padx=10, pady=(0, 10))

        tk.Button(bar, text="Add Job", width=12, command=self.add_job).pack(side="left")
        tk.Button(bar, text="Edit Selected", width=12, command=self.edit_selected).pack(side="left", padx=6)
        tk.Button(bar, text="Delete Selected", width=14, command=self.delete_selected).pack(side="left")
        tk.Button(bar, text="Follow-Up Email", width=16, command=self.generate_followup_email).pack(
            side="left", padx=6
        )

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = "SELECT id, company, role, status, date_applied, link, follow_ups FROM jobs WHERE 1=1"
        params = []

        status = self.status_filter.get()
        if status and status != "All":
            query += " AND status = ?"
            params.append(status)

        search = self.search_var.get().strip()
        if search:
            query += " AND (company LIKE ? OR role LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like])

        query += " ORDER BY date_applied DESC"

        rows = self.conn.execute(query, params).fetchall()
        for row in rows:
            job_id, company, role, status, date_applied, link, follow_ups = row
            self.tree.insert(
                "", "end", iid=str(job_id), values=(company, role, status, date_applied, link or "", follow_ups)
            )

    def get_selected_id(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return int(selection[0])

    def add_job(self):
        dialog = JobEditor(self, "Add Job")
        self.wait_window(dialog)
        if dialog.result:
            self.conn.execute(
                "INSERT INTO jobs (company, role, status, date_applied, link, follow_ups) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    dialog.result["company"],
                    dialog.result["role"],
                    dialog.result["status"],
                    dialog.result["date_applied"],
                    dialog.result["link"],
                    dialog.result["follow_ups"],
                ),
            )
            self.conn.commit()
            self.refresh()

    def edit_selected(self):
        job_id = self.get_selected_id()
        if job_id is None:
            messagebox.showinfo("No selection", "Select a job to edit.")
            return

        row = self.conn.execute(
            "SELECT company, role, status, date_applied, link, follow_ups FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
        job = {
            "company": row[0],
            "role": row[1],
            "status": row[2],
            "date_applied": row[3],
            "link": row[4] or "",
            "follow_ups": row[5],
        }

        dialog = JobEditor(self, "Edit Job", job=job)
        self.wait_window(dialog)
        if dialog.result:
            self.conn.execute(
                "UPDATE jobs SET company=?, role=?, status=?, date_applied=?, link=?, follow_ups=? WHERE id=?",
                (
                    dialog.result["company"],
                    dialog.result["role"],
                    dialog.result["status"],
                    dialog.result["date_applied"],
                    dialog.result["link"],
                    dialog.result["follow_ups"],
                    job_id,
                ),
            )
            self.conn.commit()
            self.refresh()

    def delete_selected(self):
        job_id = self.get_selected_id()
        if job_id is None:
            messagebox.showinfo("No selection", "Select a job to delete.")
            return

        if messagebox.askyesno("Confirm delete", "Delete this job entry?"):
            self.conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            self.conn.commit()
            self.refresh()

    def generate_followup_email(self):
        job_id = self.get_selected_id()
        if job_id is None:
            messagebox.showinfo("No selection", "Select a job to generate a follow-up email for.")
            return

        show_followup_email(self, self.conn, job_id)
