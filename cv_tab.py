"""
Author: Barry Boyce Jr.
Date Created: 2026-08-14
Purpose: CV Changer tab — named CV templates with a {{COMPANY}} slot that
gets swapped for a real company name to generate a per-application CV.
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from tkinter.scrolledtext import ScrolledText

from db import COMPANY_SLOT


class CvTab(tk.Frame):
    """The 'CV Changer' tab: template list, editor, and per-company generator."""

    def __init__(self, parent, conn):
        super().__init__(parent)
        self.conn = conn
        self.current_template_id = None
        self.current_template_name = None
        self.template_ids = []

        self._build_ui()

    def _build_ui(self):
        top = tk.Frame(self)
        top.pack(fill="x", padx=10, pady=(10, 4))

        tk.Label(
            top,
            text=f"Write your CV below. Click 'Insert Company Slot' anywhere you want the "
            f"company name to go — it inserts {COMPANY_SLOT}, everything else stays the same.",
            wraplength=850,
            justify="left",
        ).pack(side="left", anchor="w")

        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=10, pady=4)

        list_frame = tk.Frame(body)
        list_frame.pack(side="left", fill="y", padx=(0, 10))

        tk.Label(list_frame, text="Templates").pack(anchor="w")
        list_inner = tk.Frame(list_frame)
        list_inner.pack(fill="y", expand=True)
        self.template_listbox = tk.Listbox(list_inner, width=25, height=18, exportselection=False)
        list_vsb = ttk.Scrollbar(list_inner, orient="vertical", command=self.template_listbox.yview)
        self.template_listbox.configure(yscrollcommand=list_vsb.set)
        self.template_listbox.pack(side="left", fill="y")
        list_vsb.pack(side="left", fill="y")
        self.template_listbox.bind("<<ListboxSelect>>", self.on_template_select)

        list_btns = tk.Frame(list_frame)
        list_btns.pack(fill="x", pady=6)
        tk.Button(list_btns, text="New", width=8, command=self.new_template).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(list_btns, text="Rename", width=8, command=self.rename_template).grid(row=0, column=1, padx=2, pady=2)
        tk.Button(list_btns, text="Delete", width=8, command=self.delete_template).grid(row=1, column=0, columnspan=2, padx=2, pady=2)

        editor_frame = tk.Frame(body)
        editor_frame.pack(side="left", fill="both", expand=True)

        self.cv_text = ScrolledText(editor_frame, wrap="word", height=15)
        self.cv_text.pack(fill="both", expand=True)

        editor_btns = tk.Frame(self)
        editor_btns.pack(fill="x", padx=10, pady=(0, 10))
        tk.Button(editor_btns, text="Insert Company Slot", command=self.insert_company_slot).pack(side="left")
        tk.Button(editor_btns, text="Save Template", command=self.save_template).pack(side="left", padx=6)
        tk.Button(editor_btns, text="Clear All Templates", command=self.clear_all_data).pack(side="right")

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=10, pady=6)

        gen_bar = tk.Frame(self)
        gen_bar.pack(fill="x", padx=10, pady=(0, 4))
        tk.Label(gen_bar, text="Company name:").pack(side="left")
        self.cv_company_var = tk.StringVar()
        tk.Entry(gen_bar, textvariable=self.cv_company_var, width=30).pack(side="left", padx=6)
        tk.Button(gen_bar, text="Generate", command=self.generate_cv).pack(side="left", padx=6)
        tk.Button(gen_bar, text="Copy to Clipboard", command=self.copy_generated_cv).pack(side="left", padx=6)
        tk.Button(gen_bar, text="Save As File...", command=self.save_generated_cv).pack(side="left", padx=6)

        preview_frame = tk.Frame(self)
        preview_frame.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.cv_preview = ScrolledText(preview_frame, wrap="word", height=15, state="disabled")
        self.cv_preview.pack(fill="both", expand=True)

        self.populate_template_list()
        if self.template_ids:
            self.template_listbox.selection_set(0)
            self.on_template_select()

    def populate_template_list(self, select_id=None):
        self.template_listbox.delete(0, tk.END)
        self.template_ids = []
        rows = self.conn.execute("SELECT id, name FROM cv_templates ORDER BY name COLLATE NOCASE").fetchall()
        select_index = None
        for index, (template_id, name) in enumerate(rows):
            self.template_listbox.insert(tk.END, name)
            self.template_ids.append(template_id)
            if select_id is not None and template_id == select_id:
                select_index = index
        if select_index is not None:
            self.template_listbox.selection_set(select_index)
            self.template_listbox.see(select_index)

    def on_template_select(self, event=None):
        selection = self.template_listbox.curselection()
        if not selection:
            return
        template_id = self.template_ids[selection[0]]
        row = self.conn.execute(
            "SELECT name, content FROM cv_templates WHERE id = ?", (template_id,)
        ).fetchone()
        if row is None:
            return
        self.current_template_id = template_id
        self.current_template_name = row[0]
        self.cv_text.delete("1.0", "end")
        self.cv_text.insert("1.0", row[1])

    def new_template(self):
        self.template_listbox.selection_clear(0, tk.END)
        self.current_template_id = None
        self.current_template_name = None
        self.cv_text.delete("1.0", "end")

    def save_template(self):
        content = self.cv_text.get("1.0", "end-1c")

        if self.current_template_id is None:
            name = simpledialog.askstring("Template name", "Name this CV template:", parent=self)
            if not name or not name.strip():
                return
            name = name.strip()
            try:
                cursor = self.conn.execute(
                    "INSERT INTO cv_templates (name, content) VALUES (?, ?)", (name, content)
                )
                self.conn.commit()
            except sqlite3.IntegrityError:
                messagebox.showerror("Duplicate name", f"A template named '{name}' already exists.")
                return
            self.current_template_id = cursor.lastrowid
            self.current_template_name = name
        else:
            self.conn.execute(
                "UPDATE cv_templates SET content = ? WHERE id = ?", (content, self.current_template_id)
            )
            self.conn.commit()

        self.populate_template_list(select_id=self.current_template_id)
        messagebox.showinfo("Saved", f"Template '{self.current_template_name}' saved.")

    def rename_template(self):
        if self.current_template_id is None:
            messagebox.showinfo("No template selected", "Select a template to rename.")
            return

        new_name = simpledialog.askstring(
            "Rename template", "New name:", initialvalue=self.current_template_name, parent=self
        )
        if not new_name or not new_name.strip():
            return
        new_name = new_name.strip()

        try:
            self.conn.execute(
                "UPDATE cv_templates SET name = ? WHERE id = ?", (new_name, self.current_template_id)
            )
            self.conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate name", f"A template named '{new_name}' already exists.")
            return

        self.current_template_name = new_name
        self.populate_template_list(select_id=self.current_template_id)

    def delete_template(self):
        if self.current_template_id is None:
            messagebox.showinfo("No template selected", "Select a template to delete.")
            return

        if messagebox.askyesno("Confirm delete", f"Delete template '{self.current_template_name}'?"):
            self.conn.execute("DELETE FROM cv_templates WHERE id = ?", (self.current_template_id,))
            self.conn.commit()
            self.current_template_id = None
            self.current_template_name = None
            self.cv_text.delete("1.0", "end")
            self.populate_template_list()

    def clear_all_data(self):
        confirmed = messagebox.askyesno(
            "Clear all data",
            "Are you sure you want to clear all data in CV Changer? "
            "This action is NOT reversible.",
            icon="warning",
            default="no",
        )
        if not confirmed:
            return

        self.conn.execute("DELETE FROM cv_templates")
        self.conn.execute("DELETE FROM sqlite_sequence WHERE name = 'cv_templates'")
        # db.get_connection() re-imports this legacy setting as a "Default"
        # template whenever cv_templates is empty, so it must go too.
        self.conn.execute("DELETE FROM settings WHERE key = 'cv_template'")
        self.conn.commit()

        self.current_template_id = None
        self.current_template_name = None
        self.cv_text.delete("1.0", "end")
        self.cv_company_var.set("")
        self.cv_preview.configure(state="normal")
        self.cv_preview.delete("1.0", "end")
        self.cv_preview.configure(state="disabled")
        self.populate_template_list()

    def insert_company_slot(self):
        self.cv_text.insert(tk.INSERT, COMPANY_SLOT)

    def generate_cv(self):
        company = self.cv_company_var.get().strip()
        if not company:
            messagebox.showerror("Missing company", "Enter a company name to generate a CV.")
            return

        template = self.cv_text.get("1.0", "end-1c")
        generated = template.replace(COMPANY_SLOT, company)

        self.cv_preview.configure(state="normal")
        self.cv_preview.delete("1.0", "end")
        self.cv_preview.insert("1.0", generated)
        self.cv_preview.configure(state="disabled")

    def copy_generated_cv(self):
        content = self.cv_preview.get("1.0", "end-1c")
        if not content.strip():
            messagebox.showinfo("Nothing to copy", "Generate a CV first.")
            return
        self.clipboard_clear()
        self.clipboard_append(content)

    def save_generated_cv(self):
        content = self.cv_preview.get("1.0", "end-1c")
        if not content.strip():
            messagebox.showinfo("Nothing to save", "Generate a CV first.")
            return

        company = self.cv_company_var.get().strip() or "CV"
        template_name = self.current_template_name or "CV"
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"{template_name} - {company}.txt",
            filetypes=[("Text file", "*.txt"), ("All files", "*.*")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
