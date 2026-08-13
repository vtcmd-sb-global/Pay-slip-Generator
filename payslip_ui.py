#!/usr/bin/env python3
"""
Payslip Generator – Desktop Application
APTECH Gulshan Campus
---------------------------------------
Professional tkinter GUI for salary calculation and payslip PDF generation.

Requires: reportlab
"""

from __future__ import annotations

import os
import sys
import traceback
import calendar
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from tkinter import (
    Tk, Frame, Label, Button, Entry, StringVar, DoubleVar, IntVar,
    messagebox, filedialog, BOTH, X, Y, LEFT, RIGHT, TOP, BOTTOM,
    W, E, N, S, EW, NS, DISABLED, NORMAL, END,
)
from tkinter import ttk

# ---------------------------------------------------------------------------
# Path helpers (script + frozen PyInstaller)
# ---------------------------------------------------------------------------

def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent.resolve()


def resource_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return app_dir()


# Import core
try:
    from payslip_core import (
        calculate, fmt, generate_pdf, validate_for_generation, DEFAULT_COMPANY,
    )
except ImportError:
    sys.path.insert(0, str(app_dir()))
    from payslip_core import (
        calculate, fmt, generate_pdf, validate_for_generation, DEFAULT_COMPANY,
    )


class PayslipApp:
    def __init__(self, root: Tk):
        self.root = root
        self.root.title("Payslip Generator – APTECH Gulshan Campus")
        self.root.geometry("980x720")
        self.root.minsize(860, 640)

        base = app_dir()
        self.output_dir = base / "Output"
        self.output_dir.mkdir(exist_ok=True)

        # Tk variables
        self.vars: Dict[str, Any] = {}
        self._init_vars()

        self._build_ui()
        self._bind_live_calc()
        self._recalculate()

        # Icon
        icon_path = resource_dir() / "app_icon.ico"
        if icon_path.exists():
            try:
                self.root.iconbitmap(str(icon_path))
            except Exception:
                pass

    # ------------------------------------------------------------------ Vars
    def _init_vars(self):
        # Employee
        self.vars["emp_name"] = StringVar()
        self.vars["emp_no"] = StringVar()
        self.vars["designation"] = StringVar()
        self.vars["account_no"] = StringVar()
        self.vars["month_year"] = StringVar()

        # Settings
        self.vars["hra_percent"] = DoubleVar(value=45.0)
        self.vars["medical_percent"] = DoubleVar(value=10.0)
        self.vars["late_threshold"] = IntVar(value=3)       # every N lates = 1 day
        self.vars["days_in_month"] = IntVar(value=30)
        self.vars["day_salary_basis"] = StringVar(value="basic")  # "basic" or "gross"

        # Earnings
        self.vars["basic"] = DoubleVar(value=0.0)
        self.vars["house_rent"] = DoubleVar(value=0.0)      # auto
        self.vars["conveyance"] = DoubleVar(value=0.0)
        self.vars["medical"] = DoubleVar(value=0.0)         # auto
        self.vars["other_allowance"] = DoubleVar(value=0.0)
        self.vars["arrears"] = DoubleVar(value=0.0)

        # Deductions
        self.vars["provident_fund"] = DoubleVar(value=0.0)
        self.vars["esi"] = DoubleVar(value=0.0)
        self.vars["loan"] = DoubleVar(value=0.0)
        self.vars["income_tax"] = DoubleVar(value=0.0)
        self.vars["other_late_deduction"] = DoubleVar(value=0.0)

        # Leaves / attendance (pre-filled defaults)
        self.vars["casual_total"] = IntVar(value=4)
        self.vars["casual_avail"] = IntVar(value=0)
        self.vars["sick_total"] = IntVar(value=4)
        self.vars["sick_avail"] = IntVar(value=0)
        self.vars["annual_total"] = IntVar(value=14)
        self.vars["annual_avail"] = IntVar(value=0)
        self.vars["half_day"] = IntVar(value=0)
        self.vars["late"] = IntVar(value=0)

        # Company (editable)
        self.vars["company_name"] = StringVar(value=DEFAULT_COMPANY["company_name"])
        self.vars["company_address1"] = StringVar(value=DEFAULT_COMPANY["company_address1"])
        self.vars["company_address2"] = StringVar(value=DEFAULT_COMPANY["company_address2"])

        # Summary / computed display (readonly)
        self.vars["sum_gross"] = StringVar(value="0")
        self.vars["sum_ded"] = StringVar(value="0")
        self.vars["sum_net"] = StringVar(value="0")
        self.vars["one_day_salary"] = StringVar(value="0")
        self.vars["late_days_deducted"] = StringVar(value="0")
        self.vars["attendance_deduction"] = StringVar(value="0")

    def _collect_data(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {}
        for k, v in self.vars.items():
            if k.startswith("sum_"):
                continue
            try:
                d[k] = v.get()
            except Exception:
                d[k] = 0
        return d

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        style = ttk.Style()
        try:
            if "vista" in style.theme_names():
                style.theme_use("vista")
            elif "clam" in style.theme_names():
                style.theme_use("clam")
        except Exception:
            pass

        main = Frame(self.root, padx=10, pady=8)
        main.pack(fill=BOTH, expand=True)

        # Title
        title = Label(
            main,
            text="Payslip Generator",
            font=("Segoe UI", 16, "bold"),
            fg="#0d47a1",
        )
        title.pack(pady=(0, 2))
        Label(
            main,
            text="APTECH Gulshan Campus  •  Salary Calculator & Professional Payslip",
            font=("Segoe UI", 9),
            fg="#546e7a",
        ).pack(pady=(0, 10))

        # Notebook for tabs
        notebook = ttk.Notebook(main)
        notebook.pack(fill=BOTH, expand=True)

        tab_main = Frame(notebook, padx=8, pady=8)
        tab_company = Frame(notebook, padx=8, pady=8)
        notebook.add(tab_main, text="  Salary & Leaves  ")
        notebook.add(tab_company, text="  Company Details  ")

        self._build_main_tab(tab_main)
        self._build_company_tab(tab_company)

        # Bottom action bar
        action = Frame(main)
        action.pack(fill=X, pady=(10, 0))

        self.btn_generate = Button(
            action,
            text="▶  Generate Payslip",
            command=self._generate,
            font=("Segoe UI", 11, "bold"),
            bg="#0d47a1",
            fg="white",
            activebackground="#1565c0",
            activeforeground="white",
            width=22,
            height=1,
            relief="flat",
            cursor="hand2",
        )
        self.btn_generate.pack(side=LEFT, padx=(0, 8))

        Button(
            action,
            text="Open Output Folder",
            command=self._open_output,
            width=16,
        ).pack(side=LEFT, padx=4)

        Button(
            action,
            text="Reset All",
            command=self._reset,
            width=12,
        ).pack(side=LEFT, padx=4)

        self.status_var = StringVar(value="Ready – enter employee details and earnings")
        Label(action, textvariable=self.status_var, fg="#546e7a").pack(side=RIGHT)

    def _build_main_tab(self, parent: Frame):
        # Three columns
        left = Frame(parent)
        left.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 6))

        mid = Frame(parent)
        mid.pack(side=LEFT, fill=BOTH, expand=True, padx=6)

        right = Frame(parent)
        right.pack(side=LEFT, fill=BOTH, expand=True, padx=(6, 0))

        # ---- Employee Info ----
        emp_f = ttk.LabelFrame(left, text="  Employee Information  ", padding=8)
        emp_f.pack(fill=X, pady=(0, 8))

        self._add_entry(emp_f, "Employee Name *", "emp_name", 0)
        self._add_entry(emp_f, "Employee No", "emp_no", 1)
        self._add_entry(emp_f, "Designation", "designation", 2)
        self._add_entry(emp_f, "Account No", "account_no", 3)

        # Month & Year – dropdown selectors
        Label(emp_f, text="Month & Year *", anchor=W).grid(row=4, column=0, sticky=W, pady=3)
        date_frame = Frame(emp_f)
        date_frame.grid(row=4, column=1, sticky=EW, padx=(6, 0), pady=3)

        self.month_names = [
            "Jan", "Feb", "Mar", "Apr", "May", "Jun",
            "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
        ]
        now = datetime.now()
        self.vars["month_combo"] = StringVar(value=self.month_names[now.month - 1])
        self.vars["year_combo"] = StringVar(value=str(now.year))

        self.month_cb = ttk.Combobox(
            date_frame,
            textvariable=self.vars["month_combo"],
            values=self.month_names,
            state="readonly",
            width=6,
        )
        self.month_cb.pack(side=LEFT)
        self.month_cb.bind("<<ComboboxSelected>>", self._on_month_year_changed)

        years = [str(y) for y in range(now.year - 5, now.year + 3)]
        self.year_cb = ttk.Combobox(
            date_frame,
            textvariable=self.vars["year_combo"],
            values=years,
            state="readonly",
            width=6,
        )
        self.year_cb.pack(side=LEFT, padx=(4, 0))
        self.year_cb.bind("<<ComboboxSelected>>", self._on_month_year_changed)

        # Sync month_year string used by core / PDF
        self._sync_month_year()

        # ---- Settings ----
        set_f = ttk.LabelFrame(left, text="  Calculation Settings  ", padding=8)
        set_f.pack(fill=X)

        self._add_spin(set_f, "House Rent % of Basic", "hra_percent", 0, 0, 100, 0.5)
        self._add_spin(set_f, "Medical % of Basic", "medical_percent", 1, 0, 100, 0.5)
        self._add_spin_int(set_f, "Late threshold (lates → 1 day)", "late_threshold", 2, 1, 30)

        # Days in month – disabled, auto-detected from selected month/year
        Label(set_f, text="Days in month (auto)", anchor=W).grid(row=3, column=0, sticky=W, pady=3)
        self.days_spin = ttk.Spinbox(
            set_f,
            textvariable=self.vars["days_in_month"],
            from_=1,
            to=31,
            increment=1,
            width=10,
            justify="right",
            state="disabled",
        )
        self.days_spin.grid(row=3, column=1, sticky=E, padx=(6, 0), pady=3)
        set_f.columnconfigure(1, weight=1)
        self._update_days_in_month()

        Label(set_f, text="1-day salary basis", anchor=W).grid(row=4, column=0, sticky=W, pady=3)
        basis_frame = Frame(set_f)
        basis_frame.grid(row=4, column=1, sticky=E, padx=(6, 0), pady=3)
        ttk.Radiobutton(
            basis_frame, text="Basic", variable=self.vars["day_salary_basis"],
            value="basic", command=self._recalculate,
        ).pack(side=LEFT)
        ttk.Radiobutton(
            basis_frame, text="Gross", variable=self.vars["day_salary_basis"],
            value="gross", command=self._recalculate,
        ).pack(side=LEFT, padx=(8, 0))

        # ---- Earnings ----
        earn_f = ttk.LabelFrame(mid, text="  Earnings  ", padding=8)
        earn_f.pack(fill=X, pady=(0, 8))

        self._add_number(earn_f, "Basic Salary *", "basic", 0)
        self._add_readonly(earn_f, "House Rent (auto)", "house_rent", 1)
        self._add_number(earn_f, "Conveyance", "conveyance", 2)
        self._add_readonly(earn_f, "Medical Allowance (auto)", "medical", 3)
        self._add_number(earn_f, "Other Allowance", "other_allowance", 4)
        self._add_number(earn_f, "Arrears", "arrears", 5)

        # ---- Deductions ----
        ded_f = ttk.LabelFrame(mid, text="  Deductions  ", padding=8)
        ded_f.pack(fill=X)

        self._add_number(ded_f, "Provident Fund", "provident_fund", 0)
        self._add_number(ded_f, "E.S.I.", "esi", 1)
        self._add_number(ded_f, "Loan", "loan", 2)
        self._add_number(ded_f, "Income Tax", "income_tax", 3)
        self._add_number(ded_f, "Other Deduction", "other_late_deduction", 4)
        # Auto attendance deduction shown as readonly
        Label(ded_f, text="Late / Half-day Ded. (auto)", anchor=W).grid(row=5, column=0, sticky=W, pady=3)
        Entry(
            ded_f, textvariable=self.vars["attendance_deduction"],
            width=16, justify="right", state="readonly",
        ).grid(row=5, column=1, sticky=E, padx=(6, 0), pady=3)

        # ---- Leaves ----
        leave_f = ttk.LabelFrame(right, text="  Leaves & Attendance  ", padding=8)
        leave_f.pack(fill=X, pady=(0, 8))

        Label(leave_f, text="Type", width=10, anchor=W).grid(row=0, column=0, sticky=W)
        Label(leave_f, text="Total", width=8).grid(row=0, column=1)
        Label(leave_f, text="Avail", width=8).grid(row=0, column=2)

        self._add_leave_row(leave_f, "Casual", "casual_total", "casual_avail", 1)
        self._add_leave_row(leave_f, "Sick", "sick_total", "sick_avail", 2)
        self._add_leave_row(leave_f, "Annual", "annual_total", "annual_avail", 3)

        ttk.Separator(leave_f, orient="horizontal").grid(row=4, column=0, columnspan=3, sticky=EW, pady=6)

        self._add_int(leave_f, "Half Day", "half_day", 5)
        self._add_int(leave_f, "Late", "late", 6)

        Label(leave_f, text="Days deducted", width=12, anchor=W).grid(row=7, column=0, sticky=W, pady=2)
        Entry(
            leave_f, textvariable=self.vars["late_days_deducted"],
            width=8, justify="center", state="readonly",
        ).grid(row=7, column=1, padx=2, pady=2)

        # ---- Live Summary (with disabled boxes) ----
        sum_f = ttk.LabelFrame(right, text="  Live Summary  ", padding=10)
        sum_f.pack(fill=X)

        Label(sum_f, text="One Day Salary", font=("Segoe UI", 9)).grid(row=0, column=0, sticky=W, pady=3)
        Entry(
            sum_f, textvariable=self.vars["one_day_salary"],
            width=14, justify="right", state="readonly",
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=1, sticky=E, pady=3)

        Label(sum_f, text="Gross Income", font=("Segoe UI", 9)).grid(row=1, column=0, sticky=W, pady=3)
        Entry(
            sum_f, textvariable=self.vars["sum_gross"],
            width=14, justify="right", state="readonly",
            font=("Segoe UI", 11, "bold"), fg="#2e7d32",
        ).grid(row=1, column=1, sticky=E, pady=3)

        Label(sum_f, text="Total Deductions", font=("Segoe UI", 9)).grid(row=2, column=0, sticky=W, pady=3)
        Entry(
            sum_f, textvariable=self.vars["sum_ded"],
            width=14, justify="right", state="readonly",
            font=("Segoe UI", 11, "bold"), fg="#c62828",
        ).grid(row=2, column=1, sticky=E, pady=3)

        ttk.Separator(sum_f, orient="horizontal").grid(row=3, column=0, columnspan=2, sticky=EW, pady=6)

        Label(sum_f, text="NET Salary", font=("Segoe UI", 10, "bold")).grid(row=4, column=0, sticky=W, pady=3)
        Entry(
            sum_f, textvariable=self.vars["sum_net"],
            width=14, justify="right", state="readonly",
            font=("Segoe UI", 12, "bold"), fg="#0d47a1",
        ).grid(row=4, column=1, sticky=E, pady=3)

        sum_f.columnconfigure(1, weight=1)

        # Help text
        help_f = Frame(right)
        help_f.pack(fill=X, pady=(10, 0))
        Label(
            help_f,
            text="* Required for PDF.\n"
                 "Late: every N lates = 1 day salary deducted.\n"
                 "Half day = 0.5 day salary deducted.\n"
                 "1-day rate = Basic (or Gross) ÷ days in month.",
            font=("Segoe UI", 8),
            fg="#78909c",
            justify=LEFT,
        ).pack(anchor=W)

    def _build_company_tab(self, parent: Frame):
        f = ttk.LabelFrame(parent, text="  Company Header (appears on every payslip)  ", padding=12)
        f.pack(fill=X, pady=8)

        Label(f, text="Company Name", anchor=W).grid(row=0, column=0, sticky=W, pady=4)
        Entry(f, textvariable=self.vars["company_name"], width=70).grid(row=0, column=1, sticky=EW, padx=6, pady=4)

        Label(f, text="Address Line 1", anchor=W).grid(row=1, column=0, sticky=W, pady=4)
        Entry(f, textvariable=self.vars["company_address1"], width=70).grid(row=1, column=1, sticky=EW, padx=6, pady=4)

        Label(f, text="Address / Contact Line 2", anchor=W).grid(row=2, column=0, sticky=W, pady=4)
        Entry(f, textvariable=self.vars["company_address2"], width=70).grid(row=2, column=1, sticky=EW, padx=6, pady=4)

        f.columnconfigure(1, weight=1)

        Label(
            parent,
            text="These details are printed at the top of every generated payslip.\n"
                 "Defaults match the original APTECH letterhead.",
            font=("Segoe UI", 9),
            fg="#546e7a",
            justify=LEFT,
        ).pack(anchor=W, pady=10)

    # ---- Month / Year helpers ----
    def _sync_month_year(self):
        """Update the month_year string (e.g. Jul-2025) from the two dropdowns."""
        mon = self.vars["month_combo"].get()
        yr = self.vars["year_combo"].get()
        if mon and yr:
            self.vars["month_year"].set(f"{mon}-{yr}")
        else:
            self.vars["month_year"].set("")

    def _update_days_in_month(self):
        """Auto-set days_in_month from the selected month & year (handles leap years)."""
        try:
            mon_name = self.vars["month_combo"].get()
            year = int(self.vars["year_combo"].get())
            month_num = self.month_names.index(mon_name) + 1
            days = calendar.monthrange(year, month_num)[1]
            self.vars["days_in_month"].set(days)
        except (ValueError, IndexError):
            self.vars["days_in_month"].set(30)

    def _on_month_year_changed(self, event=None):
        self._sync_month_year()
        self._update_days_in_month()
        self._recalculate()

    # ---- helpers for form fields ----
    def _add_entry(self, parent, label, key, row):
        Label(parent, text=label, anchor=W).grid(row=row, column=0, sticky=W, pady=3)
        e = Entry(parent, textvariable=self.vars[key], width=28)
        e.grid(row=row, column=1, sticky=EW, padx=(6, 0), pady=3)
        parent.columnconfigure(1, weight=1)

    def _add_number(self, parent, label, key, row):
        Label(parent, text=label, anchor=W).grid(row=row, column=0, sticky=W, pady=3)
        e = Entry(parent, textvariable=self.vars[key], width=16, justify="right")
        e.grid(row=row, column=1, sticky=E, padx=(6, 0), pady=3)
        parent.columnconfigure(1, weight=1)

    def _add_readonly(self, parent, label, key, row):
        Label(parent, text=label, anchor=W).grid(row=row, column=0, sticky=W, pady=3)
        e = Entry(parent, textvariable=self.vars[key], width=16, justify="right", state="readonly")
        e.grid(row=row, column=1, sticky=E, padx=(6, 0), pady=3)
        parent.columnconfigure(1, weight=1)

    def _add_spin(self, parent, label, key, row, from_, to, increment):
        Label(parent, text=label, anchor=W).grid(row=row, column=0, sticky=W, pady=3)
        sp = ttk.Spinbox(
            parent,
            textvariable=self.vars[key],
            from_=from_,
            to=to,
            increment=increment,
            width=10,
            justify="right",
        )
        sp.grid(row=row, column=1, sticky=E, padx=(6, 0), pady=3)
        parent.columnconfigure(1, weight=1)

    def _add_spin_int(self, parent, label, key, row, from_, to):
        Label(parent, text=label, anchor=W).grid(row=row, column=0, sticky=W, pady=3)
        sp = ttk.Spinbox(
            parent,
            textvariable=self.vars[key],
            from_=from_,
            to=to,
            increment=1,
            width=10,
            justify="right",
        )
        sp.grid(row=row, column=1, sticky=E, padx=(6, 0), pady=3)
        parent.columnconfigure(1, weight=1)

    def _add_leave_row(self, parent, label, total_key, avail_key, row):
        Label(parent, text=label, width=10, anchor=W).grid(row=row, column=0, sticky=W, pady=2)
        Entry(parent, textvariable=self.vars[total_key], width=8, justify="center").grid(row=row, column=1, padx=2, pady=2)
        Entry(parent, textvariable=self.vars[avail_key], width=8, justify="center").grid(row=row, column=2, padx=2, pady=2)

    def _add_int(self, parent, label, key, row):
        Label(parent, text=label, width=10, anchor=W).grid(row=row, column=0, sticky=W, pady=2)
        Entry(parent, textvariable=self.vars[key], width=8, justify="center").grid(row=row, column=1, padx=2, pady=2)

    # ------------------------------------------------------------------ Live calc
    def _bind_live_calc(self):
        watch_keys = [
            "basic", "hra_percent", "medical_percent",
            "late_threshold", "days_in_month", "day_salary_basis",
            "conveyance", "other_allowance", "arrears",
            "provident_fund", "esi", "loan", "income_tax", "other_late_deduction",
            "casual_total", "casual_avail", "sick_total", "sick_avail",
            "annual_total", "annual_avail", "half_day", "late",
        ]
        for k in watch_keys:
            self.vars[k].trace_add("write", lambda *_: self._recalculate())

    def _recalculate(self):
        try:
            data = self._collect_data()
            result = calculate(data)

            self.vars["house_rent"].set(result["house_rent"])
            self.vars["medical"].set(result["medical"])

            self.vars["one_day_salary"].set(fmt(result["one_day_salary"]))
            # Show total days deducted (late days + half-day portion)
            days_txt = str(result.get("total_days_deducted", 0))
            self.vars["late_days_deducted"].set(days_txt)
            self.vars["attendance_deduction"].set(fmt(result.get("attendance_deduction", 0)))

            self.vars["sum_gross"].set(fmt(result["gross"]))
            self.vars["sum_ded"].set(fmt(result["total_deduction"]))
            self.vars["sum_net"].set(fmt(result["net_salary"]))
        except Exception:
            # Ignore transient typing errors (e.g. empty string while editing)
            pass

    # ------------------------------------------------------------------ Actions
    def _generate(self):
        data = self._collect_data()
        errors = validate_for_generation(data)
        if errors:
            messagebox.showerror(
                "Validation Error",
                "Please fix the following before generating the payslip:\n\n• " + "\n• ".join(errors),
            )
            return

        try:
            path = generate_pdf(data, output_dir=self.output_dir)
            self.status_var.set(f"Saved: {Path(path).name}")
            if messagebox.askyesno(
                "Payslip Generated",
                f"Payslip saved successfully:\n\n{path}\n\nOpen the PDF now?",
            ):
                self._open_file(path)
        except Exception as e:
            messagebox.showerror("Generation Failed", f"{e}\n\n{traceback.format_exc()}")

    def _reset(self):
        if not messagebox.askyesno("Reset", "Clear all fields and restore defaults?"):
            return
        self.vars["emp_name"].set("")
        self.vars["emp_no"].set("")
        self.vars["designation"].set("")
        self.vars["account_no"].set("")

        # Reset month/year dropdowns to current date
        now = datetime.now()
        self.vars["month_combo"].set(self.month_names[now.month - 1])
        self.vars["year_combo"].set(str(now.year))
        self._sync_month_year()
        self._update_days_in_month()

        self.vars["hra_percent"].set(45.0)
        self.vars["medical_percent"].set(10.0)
        self.vars["late_threshold"].set(3)
        self.vars["day_salary_basis"].set("basic")

        for k in (
            "basic", "conveyance", "other_allowance", "arrears",
            "provident_fund", "esi", "loan", "income_tax", "other_late_deduction",
        ):
            self.vars[k].set(0.0)

        # Restore leave defaults
        self.vars["casual_total"].set(4)
        self.vars["casual_avail"].set(0)
        self.vars["sick_total"].set(4)
        self.vars["sick_avail"].set(0)
        self.vars["annual_total"].set(14)
        self.vars["annual_avail"].set(0)
        self.vars["half_day"].set(0)
        self.vars["late"].set(0)

        self.vars["company_name"].set(DEFAULT_COMPANY["company_name"])
        self.vars["company_address1"].set(DEFAULT_COMPANY["company_address1"])
        self.vars["company_address2"].set(DEFAULT_COMPANY["company_address2"])

        self._recalculate()
        self.status_var.set("Form reset – ready for new entry")

    def _open_output(self):
        folder = self.output_dir
        folder.mkdir(parents=True, exist_ok=True)
        self._open_file(str(folder))

    def _open_file(self, path: str):
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        except Exception as e:
            messagebox.showwarning("Open Failed", f"Could not open:\n{path}\n\n{e}")


def main():
    root = Tk()
    PayslipApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
