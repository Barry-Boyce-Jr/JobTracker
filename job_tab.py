"""
Author: Barry Boyce Jr.
Date Created: 2026-08-14
Purpose: Job Applications tab — the dialog for adding/editing a job, and
the table/filter/action-bar UI that lists them. The follow-up email
button hands off to followup.py just to build/show the email — it does
not touch the tracked count or date. Raising the Follow-ups number in
the Edit dialog is what stamps today's date as the last follow-up date;
the "Reset Follow-Up Date" button clears that date back to none.
Setting status to Rejected snapshots the two computed day-counters into
frozen_days_since_applied / frozen_days_since_last_followup so they stop
advancing; moving off Rejected clears the snapshot so the live, real
elapsed-time calculation takes back over. The narrow leftmost column is
a solid red/green square (real pixels via PhotoImage, not an emoji
glyph) showing at a glance whether a row is Rejected.
"""

import json
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from db import STATUSES, REJECTED_STATUS, get_setting, set_setting
from followup import show_followup_email

COLUMN_VISIBILITY_KEY = "jobs_column_visibility"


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

        labels = ["Company", "Role", "Status", "Date Applied (YYYY-MM-DD)", "Link", "Phone", "Follow-ups"]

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

        self.phone_var = tk.StringVar(value=job.get("phone", ""))
        tk.Entry(self, textvariable=self.phone_var, width=35).grid(row=row, column=1, padx=8, pady=6)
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
        phone = self.phone_var.get().strip()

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
            "phone": phone,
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
        tk.Button(bar, text="Columns...", command=self.show_column_picker).pack(side="right", padx=(0, 6))

    def _build_table(self):
        self.columns = (
            "company",
            "role",
            "status",
            "date_applied",
            "days_since_applied",
            "link",
            "phone",
            "follow_ups",
            "days_since_last_followup",
        )
        self.headings = {
            "company": "Company",
            "role": "Role",
            "status": "Status",
            "date_applied": "Date Applied",
            "days_since_applied": "Days Since Applied",
            "link": "Link",
            "phone": "Phone",
            "follow_ups": "Follow-ups",
            "days_since_last_followup": "Days Since Last Follow-Up",
        }
        self.column_visibility = self._load_column_visibility()

        # Solid-color squares for the rejected/active indicator. Built as real
        # pixels (not an emoji glyph) so the color always renders regardless
        # of font/color-emoji support. Each image is wider than the colored
        # square itself, with transparent padding on both sides — that keeps
        # a real visual gap from the Company column no matter how the tree
        # column's own anchor/indent behaves.
        self.rejected_icon = tk.PhotoImage(width=22, height=12)
        self.rejected_icon.put("#dc2626", to=(2, 0, 14, 12))
        self.active_icon = tk.PhotoImage(width=22, height=12)
        self.active_icon.put("#16a34a", to=(2, 0, 14, 12))

        table_frame = tk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(table_frame, columns=self.columns, show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="")
        self.tree.column("#0", width=34, minwidth=34, stretch=False, anchor="w")

        column_widths = {
            "link": 220,
            "phone": 130,
            "follow_ups": 80,
            "days_since_applied": 130,
            "days_since_last_followup": 160,
        }
        for col in self.columns:
            self.tree.heading(col, text=self.headings[col])
            self.tree.column(col, width=column_widths.get(col, 150), anchor="w", stretch=False)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.tree.bind("<Double-1>", lambda e: self.edit_selected())

        self._apply_column_visibility()

    def _load_column_visibility(self):
        raw = get_setting(self.conn, COLUMN_VISIBILITY_KEY)
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return {}

    def _apply_column_visibility(self):
        visible = [col for col in self.columns if self.column_visibility.get(col, True)]
        if not visible:
            visible = list(self.columns)
        self.tree["displaycolumns"] = visible

    def show_column_picker(self):
        picker = tk.Toplevel(self)
        picker.title("Show/Hide Columns")
        picker.resizable(False, False)
        picker.transient(self)
        picker.grab_set()

        check_vars = {}
        for index, col in enumerate(self.columns):
            var = tk.BooleanVar(value=self.column_visibility.get(col, True))
            check_vars[col] = var
            tk.Checkbutton(picker, text=self.headings[col], variable=var).grid(
                row=index, column=0, sticky="w", padx=10, pady=2
            )

        def apply_and_close():
            for col, var in check_vars.items():
                self.column_visibility[col] = var.get()
            set_setting(self.conn, COLUMN_VISIBILITY_KEY, json.dumps(self.column_visibility))
            self._apply_column_visibility()
            picker.destroy()

        btn_frame = tk.Frame(picker)
        btn_frame.grid(row=len(self.columns), column=0, pady=10)
        tk.Button(btn_frame, text="Apply", width=10, command=apply_and_close).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", width=10, command=picker.destroy).pack(side="left", padx=5)

    def _build_action_bar(self):
        bar = tk.Frame(self)
        bar.pack(fill="x", padx=10, pady=(0, 10))

        tk.Button(bar, text="Add Job", width=12, command=self.add_job).pack(side="left")
        tk.Button(bar, text="Edit Selected", width=12, command=self.edit_selected).pack(side="left", padx=6)
        tk.Button(bar, text="Delete Selected", width=14, command=self.delete_selected).pack(side="left")
        tk.Button(bar, text="Follow-Up Email", width=16, command=self.generate_followup_email).pack(
            side="left", padx=6
        )
        tk.Button(bar, text="Reset Follow-Up Date", width=18, command=self.reset_followup_date).pack(
            side="left", padx=6
        )
        tk.Button(bar, text="Clear All Jobs", width=14, command=self.clear_all_jobs).pack(side="right")

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = (
            "SELECT id, company, role, status, date_applied, link, phone, follow_ups, last_followup_date, "
            "frozen_days_since_applied, frozen_days_since_last_followup FROM jobs WHERE 1=1"
        )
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
            (
                job_id,
                company,
                role,
                status,
                date_applied,
                link,
                phone,
                follow_ups,
                last_followup_date,
                frozen_days_since_applied,
                frozen_days_since_last_followup,
            ) = row

            is_frozen = status == REJECTED_STATUS

            if is_frozen:
                days_since_applied = frozen_days_since_applied if frozen_days_since_applied is not None else ""
            else:
                try:
                    days_since_applied = (date.today() - date.fromisoformat(date_applied)).days
                except ValueError:
                    days_since_applied = ""

            if is_frozen:
                days_since_last_followup = (
                    frozen_days_since_last_followup if frozen_days_since_last_followup is not None else "—"
                )
            elif last_followup_date:
                try:
                    days_since_last_followup = (date.today() - date.fromisoformat(last_followup_date)).days
                except ValueError:
                    days_since_last_followup = "—"
            else:
                days_since_last_followup = "—"

            self.tree.insert(
                "",
                "end",
                iid=str(job_id),
                image=self.rejected_icon if is_frozen else self.active_icon,
                values=(
                    company,
                    role,
                    status,
                    date_applied,
                    days_since_applied,
                    link or "",
                    phone or "",
                    follow_ups,
                    days_since_last_followup,
                ),
            )

    def get_selected_id(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return int(selection[0])

    @staticmethod
    def _days_since(date_str):
        """Days between date_str and today, or None if date_str is empty/invalid."""
        if not date_str:
            return None
        try:
            return (date.today() - date.fromisoformat(date_str)).days
        except ValueError:
            return None

    def add_job(self):
        dialog = JobEditor(self, "Add Job")
        self.wait_window(dialog)
        if not dialog.result:
            return

        fields = {
            "company": dialog.result["company"],
            "role": dialog.result["role"],
            "status": dialog.result["status"],
            "date_applied": dialog.result["date_applied"],
            "link": dialog.result["link"],
            "phone": dialog.result["phone"],
            "follow_ups": dialog.result["follow_ups"],
            "last_followup_date": date.today().isoformat() if dialog.result["follow_ups"] > 0 else None,
        }

        if fields["status"] == REJECTED_STATUS:
            fields["frozen_days_since_applied"] = self._days_since(fields["date_applied"])
            fields["frozen_days_since_last_followup"] = self._days_since(fields["last_followup_date"])

        columns = ", ".join(fields.keys())
        placeholders = ", ".join("?" for _ in fields)
        self.conn.execute(f"INSERT INTO jobs ({columns}) VALUES ({placeholders})", list(fields.values()))
        self.conn.commit()
        self.refresh()

    def edit_selected(self):
        job_id = self.get_selected_id()
        if job_id is None:
            messagebox.showinfo("No selection", "Select a job to edit.")
            return

        row = self.conn.execute(
            "SELECT company, role, status, date_applied, link, follow_ups, last_followup_date, phone "
            "FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()
        job = {
            "company": row[0],
            "role": row[1],
            "status": row[2],
            "date_applied": row[3],
            "link": row[4] or "",
            "follow_ups": row[5],
            "phone": row[7] or "",
        }
        old_last_followup_date = row[6]

        dialog = JobEditor(self, "Edit Job", job=job)
        self.wait_window(dialog)
        if not dialog.result:
            return

        fields = {
            "company": dialog.result["company"],
            "role": dialog.result["role"],
            "status": dialog.result["status"],
            "date_applied": dialog.result["date_applied"],
            "link": dialog.result["link"],
            "phone": dialog.result["phone"],
            "follow_ups": dialog.result["follow_ups"],
        }

        if dialog.result["follow_ups"] > job["follow_ups"]:
            fields["last_followup_date"] = date.today().isoformat()

        was_rejected = job["status"] == REJECTED_STATUS
        is_rejected = dialog.result["status"] == REJECTED_STATUS

        if is_rejected and not was_rejected:
            # Just turned Rejected: snapshot the live counters so they stop advancing.
            current_last_followup_date = fields.get("last_followup_date", old_last_followup_date)
            fields["frozen_days_since_applied"] = self._days_since(fields["date_applied"])
            fields["frozen_days_since_last_followup"] = self._days_since(current_last_followup_date)
        elif was_rejected and not is_rejected:
            # No longer Rejected: clear the snapshot so the real elapsed time shows again.
            fields["frozen_days_since_applied"] = None
            fields["frozen_days_since_last_followup"] = None

        set_clause = ", ".join(f"{col}=?" for col in fields)
        params = list(fields.values()) + [job_id]
        self.conn.execute(f"UPDATE jobs SET {set_clause} WHERE id=?", params)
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

    def clear_all_jobs(self):
        confirmed = messagebox.askyesno(
            "Clear all data",
            "Are you sure you want to clear all data in Job Applications? "
            "This action is NOT reversible.",
            icon="warning",
            default="no",
        )
        if not confirmed:
            return

        self.conn.execute("DELETE FROM jobs")
        self.conn.execute("DELETE FROM sqlite_sequence WHERE name = 'jobs'")
        self.conn.commit()
        self.refresh()

    def generate_followup_email(self):
        job_id = self.get_selected_id()
        if job_id is None:
            messagebox.showinfo("No selection", "Select a job to generate a follow-up email for.")
            return

        show_followup_email(self, self.conn, job_id)

    def reset_followup_date(self):
        job_id = self.get_selected_id()
        if job_id is None:
            messagebox.showinfo("No selection", "Select a job to reset the follow-up date for.")
            return

        if messagebox.askyesno("Confirm reset", "Reset the last follow-up date for this job to none?"):
            self.conn.execute("UPDATE jobs SET last_followup_date = NULL WHERE id = ?", (job_id,))
            self.conn.commit()
            self.refresh()
