#!/usr/bin/env python3
"""
Payslip Generator – Core calculation & PDF generation
APTECH Gulshan Campus
----------------------------------------------------
Shared logic used by the desktop GUI.
Keep formulas in sync with the original HTML app.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import black, HexColor

# ---------------------------------------------------------------------------
# Company defaults (editable from the UI)
# ---------------------------------------------------------------------------

DEFAULT_COMPANY = {
    "company_name": "APTECH Gulshan Campus",
    "company_address1": "Rim Jhim Mall, Office No. 307, ZC- 10 Block- 6, Gulshan-e-Iqbal, 75950 PAKISTAN",
    "company_address2": "TelePhone - 34980576-7 | EMail - info-GLS@aptech-education.com.pk",
}


def calculate(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Pure calculation – same formulas as the HTML app, plus late / half-day rules.
    Returns a new dict with all derived fields.
    """
    basic = _to_float(data.get("basic"))
    hra_pct = _to_float(data.get("hra_percent"), 45.0)
    med_pct = _to_float(data.get("medical_percent"), 10.0)

    house_rent = round(basic * hra_pct / 100.0)
    medical = round(basic * med_pct / 100.0)

    conveyance = _to_float(data.get("conveyance"))
    other_allowance = _to_float(data.get("other_allowance"))
    arrears = _to_float(data.get("arrears"))

    gross = basic + house_rent + conveyance + medical + other_allowance + arrears

    # ---- One-day salary & attendance deductions ----
    # Basis: "basic" (default) or "gross"
    basis = str(data.get("day_salary_basis") or "basic").strip().lower()
    days_in_month = max(1, _to_int(data.get("days_in_month"), 30))
    if basis == "gross":
        one_day_salary = round(gross / days_in_month) if gross else 0
    else:
        one_day_salary = round(basic / days_in_month) if basic else 0

    late_count = _to_int(data.get("late"))
    half_day_count = _to_int(data.get("half_day"))
    late_threshold = max(1, _to_int(data.get("late_threshold"), 3))  # every N lates = 1 day

    # Full days deducted from late arrivals (integer division)
    late_days_deducted = late_count // late_threshold
    # Half-days count as 0.5 day each
    half_day_deducted = half_day_count * 0.5
    total_days_deducted = late_days_deducted + half_day_deducted

    late_deduction = round(late_days_deducted * one_day_salary)
    half_day_deduction = round(half_day_deducted * one_day_salary)
    attendance_deduction = late_deduction + half_day_deduction

    pf = _to_float(data.get("provident_fund"))
    esi = _to_float(data.get("esi"))
    loan = _to_float(data.get("loan"))
    income_tax = _to_float(data.get("income_tax"))
    other_late = _to_float(data.get("other_late_deduction"))

    total_deduction = (
        pf + esi + loan + income_tax + other_late + attendance_deduction
    )
    net_salary = gross - total_deduction

    casual_total = _to_int(data.get("casual_total"))
    casual_avail = _to_int(data.get("casual_avail"))
    sick_total = _to_int(data.get("sick_total"))
    sick_avail = _to_int(data.get("sick_avail"))
    annual_total = _to_int(data.get("annual_total"))
    annual_avail = _to_int(data.get("annual_avail"))

    return {
        **data,
        "house_rent": house_rent,
        "medical": medical,
        "gross": gross,
        "one_day_salary": one_day_salary,
        "late_days_deducted": late_days_deducted,
        "half_day_deducted": half_day_deducted,
        "total_days_deducted": total_days_deducted,
        "late_deduction": late_deduction,
        "half_day_deduction": half_day_deduction,
        "attendance_deduction": attendance_deduction,
        "total_deduction": total_deduction,
        "net_salary": net_salary,
        "casual_balance": casual_total - casual_avail,
        "sick_balance": sick_total - sick_avail,
        "annual_balance": annual_total - annual_avail,
    }


def fmt(n: Any) -> str:
    """Format number for display / PDF. Zero → '0', empty → '—'."""
    if n is None or n == "":
        return "—"
    try:
        val = float(n)
        if val == 0:
            return "0"
        return f"{int(round(val)):,}"
    except (ValueError, TypeError):
        return "—"


def fmt_opt(n: Any) -> str:
    """Like fmt, but treats 0 / empty as em-dash (for optional fields)."""
    if n is None or n == "":
        return "—"
    try:
        val = float(n)
        if val == 0:
            return "—"
        return f"{int(round(val)):,}"
    except (ValueError, TypeError):
        return "—"


def _to_float(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (ValueError, TypeError):
        return default


def _to_int(v: Any, default: int = 0) -> int:
    if v is None or v == "":
        return default
    try:
        return int(float(v))
    except (ValueError, TypeError):
        return default


# ---------------------------------------------------------------------------
# PDF drawing – professional modern design
# ---------------------------------------------------------------------------

# Brand colours
BRAND = HexColor("#0d47a1")
BRAND_LIGHT = HexColor("#e3f2fd")
BRAND_MID = HexColor("#1565c0")
ACCENT_GREEN = HexColor("#1b5e20")
ACCENT_GREEN_BG = HexColor("#e8f5e9")
ACCENT_RED = HexColor("#b71c1c")
ROW_ALT = HexColor("#f5f7fa")
LINE_GRAY = HexColor("#cfd8dc")
TEXT_DARK = HexColor("#212121")
TEXT_MUTED = HexColor("#546e7a")


def _rounded_rect(c, x, y, w, h, r=3, fill=None, stroke=None, stroke_width=0.5):
    """Simple rounded rectangle helper."""
    c.saveState()
    if fill is not None:
        c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(stroke_width)
    p = c.beginPath()
    p.moveTo(x + r, y)
    p.lineTo(x + w - r, y)
    p.arcTo(x + w - 2 * r, y, x + w, y + 2 * r, -90, 90)
    p.lineTo(x + w, y + h - r)
    p.arcTo(x + w - 2 * r, y + h - 2 * r, x + w, y + h, 0, 90)
    p.lineTo(x + r, y + h)
    p.arcTo(x, y + h - 2 * r, x + 2 * r, y + h, 90, 90)
    p.lineTo(x, y + r)
    p.arcTo(x, y, x + 2 * r, y + 2 * r, 180, 90)
    p.close()
    if fill is not None and stroke is not None:
        c.drawPath(p, fill=1, stroke=1)
    elif fill is not None:
        c.drawPath(p, fill=1, stroke=0)
    else:
        c.drawPath(p, fill=0, stroke=1)
    c.restoreState()


def draw_payslip(c: canvas.Canvas, d: Dict[str, Any], width: float, height: float) -> None:
    margin = 14 * mm
    left = margin
    right = width - margin
    content_w = right - left
    y = height - 12 * mm

    company_name = d.get("company_name") or DEFAULT_COMPANY["company_name"]
    addr1 = d.get("company_address1") or DEFAULT_COMPANY["company_address1"]
    addr2 = d.get("company_address2") or DEFAULT_COMPANY["company_address2"]

    # ── Top brand bar ──────────────────────────────────────────────────────
    bar_h = 18 * mm
    c.setFillColor(BRAND)
    c.rect(0, height - bar_h, width, bar_h, fill=1, stroke=0)

    # Accent strip under bar
    c.setFillColor(BRAND_MID)
    c.rect(0, height - bar_h - 1.2 * mm, width, 1.2 * mm, fill=1, stroke=0)

    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2, height - 8 * mm, company_name)

    c.setFont("Helvetica", 7.5)
    c.drawCentredString(width / 2, height - 12.5 * mm, addr1)
    c.drawCentredString(width / 2, height - 15.8 * mm, addr2)

    y = height - bar_h - 8 * mm

    # ── Title badge ────────────────────────────────────────────────────────
    title = "PAYSLIP"
    c.setFont("Helvetica-Bold", 11)
    tw = c.stringWidth(title, "Helvetica-Bold", 11)
    badge_w = tw + 14 * mm
    badge_x = (width - badge_w) / 2
    _rounded_rect(c, badge_x, y - 1.5 * mm, badge_w, 7 * mm, r=2.5,
                  fill=BRAND_LIGHT, stroke=BRAND, stroke_width=0.8)
    c.setFillColor(BRAND)
    c.drawCentredString(width / 2, y + 0.8 * mm, title)
    y -= 11 * mm

    # ── Employee info card ─────────────────────────────────────────────────
    # Three rows (name/no, designation/month, account) need enough height
    info_h = 34 * mm
    _rounded_rect(c, left, y - info_h + 4 * mm, content_w, info_h, r=3,
                  fill=HexColor("#fafbfc"), stroke=LINE_GRAY, stroke_width=0.6)

    pad = 4 * mm
    ix = left + pad
    iy = y - 2.5 * mm
    col_mid = left + content_w / 2 + 2 * mm

    def _info_row(label, value, x, yy, value_right=False):
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 7.5)
        c.drawString(x, yy, label.upper())
        c.setFillColor(TEXT_DARK)
        c.setFont("Helvetica-Bold", 9.5)
        if value_right:
            c.drawRightString(right - pad, yy - 4 * mm, str(value or "—"))
        else:
            c.drawString(x, yy - 4 * mm, str(value or "—"))

    _info_row("Employee Name", d.get("emp_name"), ix, iy)
    _info_row("Employee No", d.get("emp_no"), col_mid, iy)

    iy -= 10 * mm
    _info_row("Designation", d.get("designation"), ix, iy)
    _info_row("Month & Year", d.get("month_year"), col_mid, iy)

    iy -= 10 * mm
    _info_row("Account No", d.get("account_no"), ix, iy)

    y = y - info_h - 3 * mm

    # ── Earnings / Deductions table ────────────────────────────────────────
    mid_x = left + content_w / 2
    gap = 3 * mm
    col_w = (content_w - gap) / 2
    earn_x = left
    ded_x = mid_x + gap / 2

    # Section headers
    hdr_h = 7 * mm
    c.setFillColor(BRAND)
    c.roundRect(earn_x, y - hdr_h + 2 * mm, col_w, hdr_h, 2, fill=1, stroke=0)
    c.roundRect(ded_x, y - hdr_h + 2 * mm, col_w, hdr_h, 2, fill=1, stroke=0)

    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(earn_x + 3 * mm, y - 2.5 * mm, "EARNINGS")
    c.drawRightString(earn_x + col_w - 3 * mm, y - 2.5 * mm, "AMOUNT")
    c.drawString(ded_x + 3 * mm, y - 2.5 * mm, "DEDUCTIONS")
    c.drawRightString(ded_x + col_w - 3 * mm, y - 2.5 * mm, "AMOUNT")

    y -= hdr_h + 1 * mm

    att_ded = d.get("attendance_deduction") or 0
    # (label, value, is_optional) — optional zeros display as "—"
    earn_rows = [
        ("Basic Salary", d.get("basic"), False),
        ("House Rent", d.get("house_rent"), False),
        ("Conveyance", d.get("conveyance"), True),
        ("Medical Allowance", d.get("medical"), False),
        ("Other Allowance", d.get("other_allowance"), True),
        ("Arrears", d.get("arrears"), True),
    ]
    ded_rows = [
        ("Provident Fund", d.get("provident_fund"), True),
        ("E.S.I.", d.get("esi"), True),
        ("Loan", d.get("loan"), True),
        ("Income Tax", d.get("income_tax"), True),
        ("Other Deduction", d.get("other_late_deduction"), True),
        ("Late / Half-day Ded.", att_ded, True),
    ]

    row_h = 5.8 * mm
    for i in range(len(earn_rows)):
        bg = ROW_ALT if i % 2 == 0 else HexColor("#ffffff")
        c.setFillColor(bg)
        c.rect(earn_x, y - row_h + 1.5 * mm, col_w, row_h, fill=1, stroke=0)
        c.rect(ded_x, y - row_h + 1.5 * mm, col_w, row_h, fill=1, stroke=0)

        earn_label, earn_val, earn_opt = earn_rows[i]
        ded_label, ded_val, ded_opt = ded_rows[i]

        c.setFillColor(TEXT_DARK)
        c.setFont("Helvetica", 8.5)
        c.drawString(earn_x + 3 * mm, y - 2 * mm, earn_label)
        earn_str = fmt_opt(earn_val) if earn_opt else fmt(earn_val)
        c.drawRightString(earn_x + col_w - 3 * mm, y - 2 * mm, earn_str)

        c.drawString(ded_x + 3 * mm, y - 2 * mm, ded_label)
        ded_str = fmt_opt(ded_val) if ded_opt else fmt(ded_val)
        if ded_val and float(ded_val or 0) > 0 and "Late" in ded_label:
            c.setFillColor(ACCENT_RED)
        c.drawRightString(ded_x + col_w - 3 * mm, y - 2 * mm, ded_str)
        c.setFillColor(TEXT_DARK)

        y -= row_h

    # Totals row
    tot_h = 7 * mm
    c.setFillColor(BRAND_LIGHT)
    c.rect(earn_x, y - tot_h + 2 * mm, col_w, tot_h, fill=1, stroke=0)
    c.rect(ded_x, y - tot_h + 2 * mm, col_w, tot_h, fill=1, stroke=0)

    c.setStrokeColor(BRAND)
    c.setLineWidth(0.7)
    c.line(earn_x, y + 2 * mm, earn_x + col_w, y + 2 * mm)
    c.line(ded_x, y + 2 * mm, ded_x + col_w, y + 2 * mm)

    c.setFillColor(BRAND)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(earn_x + 3 * mm, y - 2.2 * mm, "Gross Income")
    c.drawRightString(earn_x + col_w - 3 * mm, y - 2.2 * mm, fmt(d.get("gross")))
    c.drawString(ded_x + 3 * mm, y - 2.2 * mm, "Total Deduction")
    c.drawRightString(ded_x + col_w - 3 * mm, y - 2.2 * mm, fmt(d.get("total_deduction")))

    y -= tot_h + 6 * mm

    # ── Leaves table ───────────────────────────────────────────────────────
    leaves_w = content_w * 0.58
    leaves_x = left

    c.setFillColor(BRAND)
    c.roundRect(leaves_x, y - 5 * mm, leaves_w, 6.5 * mm, 2, fill=1, stroke=0)
    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(leaves_x + 3 * mm, y - 2.8 * mm, "LEAVES")
    c.drawCentredString(leaves_x + leaves_w * 0.38, y - 2.8 * mm, "Total")
    c.drawCentredString(leaves_x + leaves_w * 0.58, y - 2.8 * mm, "Avail")
    c.drawCentredString(leaves_x + leaves_w * 0.80, y - 2.8 * mm, "Balance")

    y -= 7.5 * mm
    leave_rows = [
        ("Casual", d.get("casual_total"), d.get("casual_avail"), d.get("casual_balance")),
        ("Sick", d.get("sick_total"), d.get("sick_avail"), d.get("sick_balance")),
        ("Annual", d.get("annual_total"), d.get("annual_avail"), d.get("annual_balance")),
    ]
    lh = 5.2 * mm
    leaves_body_top = y + 1.5 * mm

    for i, (label, total, avail, bal) in enumerate(leave_rows):
        bg = ROW_ALT if i % 2 == 0 else HexColor("#ffffff")
        c.setFillColor(bg)
        c.rect(leaves_x, y - lh + 1.5 * mm, leaves_w, lh, fill=1, stroke=0)
        c.setFillColor(TEXT_DARK)
        c.setFont("Helvetica", 8)
        c.drawString(leaves_x + 3 * mm, y - 1.8 * mm, label)
        c.drawCentredString(leaves_x + leaves_w * 0.38, y - 1.8 * mm, str(total if total is not None else 0))
        # Show 0 as "—" for avail when nothing taken
        avail_str = str(avail) if avail else "—"
        c.drawCentredString(leaves_x + leaves_w * 0.58, y - 1.8 * mm, avail_str)
        c.drawCentredString(leaves_x + leaves_w * 0.80, y - 1.8 * mm, str(bal if bal is not None else 0))
        y -= lh

    # Half day / Late — count under Total column (clearer than under Avail)
    for i, (label, val) in enumerate([("Half day", d.get("half_day")), ("Late", d.get("late"))]):
        bg = ROW_ALT if (len(leave_rows) + i) % 2 == 0 else HexColor("#ffffff")
        c.setFillColor(bg)
        c.rect(leaves_x, y - lh + 1.5 * mm, leaves_w, lh, fill=1, stroke=0)
        c.setFillColor(TEXT_DARK)
        c.setFont("Helvetica", 8)
        c.drawString(leaves_x + 3 * mm, y - 1.8 * mm, label)
        c.drawCentredString(leaves_x + leaves_w * 0.38, y - 1.8 * mm, str(val) if val else "—")
        c.drawCentredString(leaves_x + leaves_w * 0.58, y - 1.8 * mm, "—")
        c.drawCentredString(leaves_x + leaves_w * 0.80, y - 1.8 * mm, "—")
        y -= lh

    leaves_body_bottom = y + 1.5 * mm
    c.setStrokeColor(LINE_GRAY)
    c.setLineWidth(0.5)
    c.rect(leaves_x, leaves_body_bottom, leaves_w, leaves_body_top - leaves_body_bottom, fill=0, stroke=1)

    # Note under leaves
    y -= 4 * mm
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 7.5)
    note = (
        f"One day salary: {fmt(d.get('one_day_salary'))}   ·   "
        f"Days deducted (late/half): {d.get('total_days_deducted', 0)}"
    )
    c.drawString(leaves_x, y, note)

    # ── NET salary highlight box (right side, aligned with leaves) ─────────
    net_box_w = content_w * 0.36
    net_box_x = right - net_box_w
    # Align top of net box with leaves header area
    net_box_h = 22 * mm
    net_box_y = leaves_body_top + 6.5 * mm   # roughly level with leaves header

    _rounded_rect(c, net_box_x, net_box_y - net_box_h, net_box_w, net_box_h,
                  r=4, fill=ACCENT_GREEN_BG, stroke=ACCENT_GREEN, stroke_width=1.2)

    c.setFillColor(ACCENT_GREEN)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(net_box_x + net_box_w / 2, net_box_y - 6 * mm, "NET SALARY")

    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(net_box_x + net_box_w / 2, net_box_y - 13 * mm, fmt(d.get("net_salary")))

    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 7)
    c.drawCentredString(net_box_x + net_box_w / 2, net_box_y - 18 * mm, "Payable amount")

    # ── Signature area ─────────────────────────────────────────────────────
    y = min(y - 10 * mm, net_box_y - net_box_h - 8 * mm)

    c.setStrokeColor(LINE_GRAY)
    c.setLineWidth(0.6)
    sig_w = 50 * mm
    c.line(right - sig_w, y, right, y)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica-Oblique", 8)
    c.drawRightString(right, y - 4 * mm, "Authorized Signature")

    # ── Footer ─────────────────────────────────────────────────────────────
    c.setFillColor(BRAND)
    c.rect(0, 0, width, 8 * mm, fill=1, stroke=0)
    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica", 7)
    c.drawCentredString(width / 2, 3 * mm,
                        "This is a computer-generated payslip.  ·  APTECH COMPUTER EDUCATION")


def generate_pdf(data: Dict[str, Any], filename: Optional[str] = None, output_dir: Optional[Path] = None) -> str:
    """
    Calculate + write a professional A4 payslip PDF.
    Returns the absolute path of the created file.
    """
    d = calculate(data)

    if filename is None:
        name = (d.get("emp_name") or "Employee").replace(" ", "_")[:30]
        month = (d.get("month_year") or "Payslip").replace("-", "").replace(" ", "")
        filename = f"Payslip_{name}_{month}.pdf"

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        filepath = output_dir / filename
    else:
        filepath = Path(filename)

    # Avoid overwrite
    if filepath.exists():
        stem = filepath.stem
        counter = 2
        while filepath.exists():
            filepath = filepath.with_name(f"{stem}_{counter}.pdf")
            counter += 1

    c = canvas.Canvas(str(filepath), pagesize=A4)
    draw_payslip(c, d, *A4)
    c.save()
    return str(filepath.resolve())


def validate_for_generation(data: Dict[str, Any]) -> list[str]:
    """
    Return a list of human-readable validation errors.
    Empty list means the data is ready for PDF generation.
    """
    errors: list[str] = []

    if not (data.get("emp_name") or "").strip():
        errors.append("Employee Name is required.")

    if not (data.get("month_year") or "").strip():
        errors.append("Month & Year is required.")

    basic = _to_float(data.get("basic"))
    if basic < 0:
        errors.append("Basic Salary cannot be negative.")
    if basic == 0 and not any(
        _to_float(data.get(k)) > 0
        for k in ("conveyance", "other_allowance", "arrears")
    ):
        errors.append("Please enter at least Basic Salary or other earnings.")

    for label, key in [
        ("House Rent %", "hra_percent"),
        ("Medical %", "medical_percent"),
    ]:
        pct = _to_float(data.get(key), -1)
        if pct < 0 or pct > 100:
            errors.append(f"{label} must be between 0 and 100.")

    for label, key in [
        ("Conveyance", "conveyance"),
        ("Other Allowance", "other_allowance"),
        ("Arrears", "arrears"),
        ("Provident Fund", "provident_fund"),
        ("E.S.I.", "esi"),
        ("Loan", "loan"),
        ("Income Tax", "income_tax"),
        ("Other/Late Deduction", "other_late_deduction"),
    ]:
        if _to_float(data.get(key)) < 0:
            errors.append(f"{label} cannot be negative.")

    for label, key in [
        ("Casual Total", "casual_total"),
        ("Casual Availed", "casual_avail"),
        ("Sick Total", "sick_total"),
        ("Sick Availed", "sick_avail"),
        ("Annual Total", "annual_total"),
        ("Annual Availed", "annual_avail"),
        ("Half Day", "half_day"),
        ("Late", "late"),
        ("Late Threshold", "late_threshold"),
        ("Days in Month", "days_in_month"),
    ]:
        if _to_int(data.get(key)) < 0:
            errors.append(f"{label} cannot be negative.")

    if _to_int(data.get("late_threshold"), 3) < 1:
        errors.append("Late Threshold must be at least 1.")
    if _to_int(data.get("days_in_month"), 30) < 1:
        errors.append("Days in Month must be at least 1.")

    # Logical leave checks
    if _to_int(data.get("casual_avail")) > _to_int(data.get("casual_total")):
        errors.append("Casual Availed cannot exceed Casual Total.")
    if _to_int(data.get("sick_avail")) > _to_int(data.get("sick_total")):
        errors.append("Sick Availed cannot exceed Sick Total.")
    if _to_int(data.get("annual_avail")) > _to_int(data.get("annual_total")):
        errors.append("Annual Availed cannot exceed Annual Total.")

    return errors
