"""
Author: Barry Boyce Jr.
Date Created: 2026-08-14
Purpose: Entry point for the Job Search Tracker — builds the main window
and wires the Job Applications and CV Changer tabs together.
Run with: python main.py
Data is stored in jobs.db (SQLite) in this folder.
"""

import tkinter as tk
from tkinter import ttk

from db import get_connection
from job_tab import JobsTab
from cv_tab import CvTab


class JobTrackerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Job Search Tracker")
        self.geometry("900x600")
        self.conn = get_connection()

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        jobs_tab = JobsTab(notebook, self.conn)
        cv_tab = CvTab(notebook, self.conn)
        notebook.add(jobs_tab, text="Job Applications")
        notebook.add(cv_tab, text="CV Changer")


if __name__ == "__main__":
    app = JobTrackerApp()
    app.mainloop()
