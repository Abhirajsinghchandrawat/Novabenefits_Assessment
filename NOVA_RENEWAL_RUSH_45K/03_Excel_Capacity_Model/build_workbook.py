"""
Phase 3 — Dynamic Live-Formula Excel Workbook Builder (`Nova_Renewal_Rush_45K.xlsx`).
Generates all 6 required sheets (`INPUTS`, `DAILY_ENGINE`, `SCENARIOS`,
`DECISION_ANALYSIS`, `EXECUTIVE_DASHBOARD`, `AUDIT_AND_RECONCILIATION`) with 100%
live Excel formulas, zero static Python value pastes over calculated cells, zero
circular references, and 40 dynamic client slots.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ENGINE_DIR = Path(__file__).resolve().parents[1] / "02_Calculation_Engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from nova_engine import load_default_config

# Styling constants
FONT_FAMILY = "Calibri"
NAVY_FILL = PatternFill("solid", fgColor="1B365D")
SLATE_FILL = PatternFill("solid", fgColor="2C5282")
SUBHEADER_FILL = PatternFill("solid", fgColor="D9E1F2")
INPUT_FILL = PatternFill("solid", fgColor="EDF4FF")
TOTAL_FILL = PatternFill("solid", fgColor="F2F4F8")
PASS_FILL = PatternFill("solid", fgColor="E6F4EA")
ZEBRA_FILL = PatternFill("solid", fgColor="F9FAFC")
CARD_FILL = PatternFill("solid", fgColor="F7FAFC")

WHITE_BOLD = Font(name=FONT_FAMILY, size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name=FONT_FAMILY, size=14, bold=True, color="1B365D")
SECTION_FONT = Font(name=FONT_FAMILY, size=11, bold=True, color="1B365D")
HEADER_FONT = Font(name=FONT_FAMILY, size=10, bold=True, color="1B365D")
INPUT_FONT = Font(name=FONT_FAMILY, size=10, bold=False, color="0000CC")
FORMULA_FONT = Font(name=FONT_FAMILY, size=10, bold=False, color="111111")
BOLD_FONT = Font(name=FONT_FAMILY, size=10, bold=True, color="111111")
KPI_VAL_FONT = Font(name=FONT_FAMILY, size=14, bold=True, color="1B365D")

THIN_GRAY = Side(border_style="thin", color="CBD5E0")
MED_NAVY = Side(border_style="medium", color="1B365D")
DOUBLE_BOTTOM = Side(border_style="double", color="1B365D")

CELL_BORDER = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
TOTAL_BORDER = Border(top=THIN_GRAY, bottom=DOUBLE_BOTTOM, left=THIN_GRAY, right=THIN_GRAY)

NUM_SLOTS = 40          # 25 initial clients + 15 expansion slots (INPUTS rows 26..65)
CLIENT_START_ROW = 26
CLIENT_END_ROW = CLIENT_START_ROW + NUM_SLOTS - 1  # 65
CLIENT_TOTAL_ROW = CLIENT_END_ROW + 1              # 66

NUM_DAYS = 46           # 15 Feb 2027 .. 1 Apr 2027


def _style_range(ws, min_col, min_row, max_col, max_row, font=None, fill=None, border=None, alignment=None, num_format=None):
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if border:
                cell.border = border
            if alignment:
                cell.alignment = alignment
            if num_format:
                cell.number_format = num_format


def _write_engine_block(
    ws,
    start_row: int,
    block_title: str,
    use_hiring_expr: str,      # e.g. "INPUTS!$F$5" or "0"
    decision_date_expr: str,   # e.g. "INPUTS!$F$6" or "(INPUTS!$F$6+5)"
    use_templates: bool,       # True -> INPUTS cols L & M; False -> INPUTS cols P & Q
    use_auto_expr: str,        # e.g. 'OR(UPPER(TRIM(TEXT(INPUTS!$F$13,"")))="YES",INPUTS!$F$13=TRUE,INPUTS!$F$13=1)' or "FALSE"
    auto_req_date_expr: str,   # e.g. "INPUTS!$F$14"
    include_helper_headers: bool = True,
) -> dict[str, int]:
    """
    Writes a 100% live-formula 46-day Cohort-FIFO operational simulation block starting at
    `start_row` (title at `start_row`, headers at `start_row+1`, data at `start_row+2 .. start_row+47`,
    totals/snapshot at `start_row+48`).
    Returns row metadata dictionary.
    """
    title_row = start_row
    hdr_row = start_row + 1
    first_data_row = start_row + 2
    last_data_row = first_data_row + NUM_DAYS - 1
    tot_row = last_data_row + 1

    ws.cell(title_row, 1, block_title).font = SECTION_FONT

    headers = [
        "Date",                          # A (1)
        "Day",                           # B (2)
        "Ops Workday",                   # C (3)
        "Mon-Sat Flag",                  # D (4)
        "Automation Live",               # E (5)
        "Assoc. Prod/Day",               # F (6)
        "1. New Arrivals",               # G (7)
        "2. HR Corrections Ret.",        # H (8)
        "4. Opening Backlog",            # I (9)
        "3. Total Available",            # J (10)
        "5. Perm. Capacity",             # K (11)
        "6. Contract Capacity",          # L (12)
        "7. Total Val. Capacity",        # M (13)
        "8. Records Validated",          # N (14)
        "9. Closing Backlog",            # O (15)
        "10. Caught Errors",             # P (16)
        "11. Clean Uploaded",            # Q (17)
        "12. Missed Uploaded",           # R (18)
        "13. Total Uploads",             # S (19)
        "14. Endorsements",              # T (20)
        "15. Insurer Rejections",        # U (21)
        "16. Awaiting Endorsement",      # V (22)
        "17. Awaiting E-Card",           # W (23)
        "18. Daily E-Cards",             # X (24)
        "19. Cumulative E-Cards",        # Y (25)
        "20. Unresolved Lives",          # Z (26)
        "Pending HR Correction",         # AA (27)
        "Not Yet Arrived",               # AB (28)
        "Daily Contract Cost (INR)",     # AC (29)
        "Cap. Utilisation %",            # AD (30)
        "Queue Pos After Rework",        # AE (31)
        "Cum Queue Arrivals",            # AF (32)
        "Cum Records Validated",         # AG (33)
        "Cum Initial Errors Val.",       # AH (34)
        "Cum Caught Errors Val.",        # AI (35)
    ]

    # Client helper column blocks:
    # Block S (Queue Start Pos): cols 36 .. 75 (AJ .. BW)
    # Block E (Cum Total Errors): cols 76 .. 115 (BX .. DK)
    # Block K (Cum Caught Errors): cols 116 .. 155 (DL .. EY)
    s_col_start = 36
    e_col_start = s_col_start + NUM_SLOTS  # 76
    k_col_start = e_col_start + NUM_SLOTS  # 116

    s_start_letter = get_column_letter(s_col_start)
    e_start_letter = get_column_letter(e_col_start)
    e_end_letter = get_column_letter(e_col_start + NUM_SLOTS - 1)
    k_start_letter = get_column_letter(k_col_start)
    k_end_letter = get_column_letter(k_col_start + NUM_SLOTS - 1)

    for idx, h in enumerate(headers, start=1):
        c = ws.cell(hdr_row, idx, h)
        c.font = WHITE_BOLD
        c.fill = NAVY_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CELL_BORDER

    if include_helper_headers:
        for slot in range(1, NUM_SLOTS + 1):
            ws.cell(hdr_row, s_col_start + slot - 1, f"S_Slot{slot}").font = HEADER_FONT
            ws.cell(hdr_row, e_col_start + slot - 1, f"E_Slot{slot}").font = HEADER_FONT
            ws.cell(hdr_row, k_col_start + slot - 1, f"K_Slot{slot}").font = HEADER_FONT

    err_col_letter = "L" if use_templates else "P"
    caught_col_letter = "M" if use_templates else "Q"

    f_r = first_data_row
    for d_idx in range(NUM_DAYS):
        r = first_data_row + d_idx
        is_first = d_idx == 0

        # A: Date
        ws.cell(r, 1, "=INPUTS!$B$5" if is_first else f"=A{r-1}+1").number_format = "yyyy-mm-dd"
        # B: Day
        ws.cell(r, 2, f'=TEXT(A{r},"ddd")')
        # C: Ops Workday
        ws.cell(
            r,
            3,
            f'=IF(OR(WEEKDAY(A{r},2)<7,INPUTS!$B$11="Yes"),1,0)',
        )
        # D: Mon-Sat Flag (for engineering build)
        ws.cell(r, 4, f"=IF(WEEKDAY(A{r},2)<7,1,0)")
        # E: Automation Live
        if is_first:
            ws.cell(
                r,
                5,
                f"=IF(AND({use_auto_expr},ISNUMBER({auto_req_date_expr}),A{r}>=MAX({auto_req_date_expr},INPUTS!$F$15),0>=INPUTS!$F$16),1,0)",
            )
        else:
            ws.cell(
                r,
                5,
                f'=IF(AND({use_auto_expr},ISNUMBER({auto_req_date_expr}),A{r}>=MAX({auto_req_date_expr},INPUTS!$F$15),COUNTIFS($A${f_r}:A{r-1},">="&MAX({auto_req_date_expr},INPUTS!$F$15),$D${f_r}:D{r-1},1)>=INPUTS!$F$16),1,0)',
            )
        # F: Associate Productivity
        ws.cell(r, 6, f"=IF(E{r}=1,INPUTS!$F$17,INPUTS!$B$9)")
        # G: 1. New Arrivals
        ws.cell(
            r,
            7,
            f"=SUMIFS(INPUTS!$D${CLIENT_START_ROW}:$D${CLIENT_END_ROW},INPUTS!$E${CLIENT_START_ROW}:$E${CLIENT_END_ROW},A{r},INPUTS!$I${CLIENT_START_ROW}:$I${CLIENT_END_ROW},1)",
        )
        # H: 2. HR Corrections Returning (strictly from rows above!)
        if is_first:
            ws.cell(r, 8, "=0")
        else:
            ws.cell(
                r,
                8,
                f"=SUMIFS($P${f_r}:P{r-1},$A${f_r}:A{r-1},A{r}-INPUTS!$B$15)+SUMIFS($U${f_r}:U{r-1},$A${f_r}:A{r-1},A{r}-INPUTS!$B$15)",
            )
        # I: 4. Opening Backlog
        ws.cell(r, 9, "=0" if is_first else f"=O{r-1}")
        # J: 3. Total Available
        ws.cell(r, 10, f"=I{r}+G{r}+H{r}")
        # K: 5. Permanent Capacity
        ws.cell(r, 11, f"=IF(C{r}=1,ROUND(INPUTS!$B$8*F{r},0),0)")
        # L: 6. Contract Capacity
        elig_dt = f"({decision_date_expr}+INPUTS!$F$7)"
        ws.cell(
            r,
            12,
            f'=IF(AND({use_hiring_expr}>0,C{r}=1,A{r}>={elig_dt},A{r}<=INPUTS!$B$7),ROUND({use_hiring_expr}*F{r}*IF(COUNTIFS($A${f_r}:A{r},">="&{elig_dt},$C${f_r}:C{r},1)<=INPUTS!$F$8,INPUTS!$F$9,INPUTS!$F$10),0),0)',
        )
        # M: 7. Total Validation Capacity
        ws.cell(r, 13, f"=K{r}+L{r}")
        # N: 8. Records Validated
        ws.cell(r, 14, f"=MIN(M{r},J{r})")
        # O: 9. Closing Backlog
        ws.cell(r, 15, f"=J{r}-N{r}")

        # AE (31): Queue Pos After Rework
        ws.cell(r, 31, f"=H{r}" if is_first else f"=AF{r-1}+H{r}")
        # AF (32): Cum Queue Arrivals
        ws.cell(r, 32, f"=AE{r}+G{r}")
        # AG (33): Cum Records Validated
        ws.cell(r, 33, f"=N{r}" if is_first else f"=AG{r-1}+N{r}")

        # Client cohort interval-overlap & Two-Stage QUOTIENT helper columns (cols 36..155)
        for slot_idx in range(NUM_SLOTS):
            rc = CLIENT_START_ROW + slot_idx
            sc = s_col_start + slot_idx
            ec = e_col_start + slot_idx
            kc = k_col_start + slot_idx
            sc_let = get_column_letter(sc)
            ec_let = get_column_letter(ec)

            if is_first:
                ws.cell(
                    r,
                    sc,
                    f"=IF(AND(INPUTS!$I${rc}=1,INPUTS!$E${rc}=$A{r}),$AE{r}+INPUTS!$R${rc},-1)",
                )
            else:
                ws.cell(
                    r,
                    sc,
                    f"=IF({sc_let}{r-1}>=0,{sc_let}{r-1},IF(AND(INPUTS!$I${rc}=1,INPUTS!$E${rc}=$A{r}),$AE{r}+INPUTS!$R${rc},-1))",
                )

            # Cum Total Errors validated for slot
            u_expr = f"MAX(0,MIN(INPUTS!$D${rc},$AG{r}-{sc_let}{r}))"
            ws.cell(
                r,
                ec,
                f"=IF(OR({sc_let}{r}<0,INPUTS!$D${rc}<=0),0,QUOTIENT(2*INPUTS!${err_col_letter}${rc}*{u_expr}+INPUTS!$D${rc},2*INPUTS!$D${rc}))",
            )
            # Cum Caught Errors validated for slot
            ws.cell(
                r,
                kc,
                f"=IF(INPUTS!${err_col_letter}${rc}<=0,0,QUOTIENT(2*INPUTS!${caught_col_letter}${rc}*{ec_let}{r}+INPUTS!${err_col_letter}${rc},2*INPUTS!${err_col_letter}${rc}))",
            )

        # AH (34): Cum Initial Errors Validated across all 40 client slots
        ws.cell(r, 34, f"=SUM({e_start_letter}{r}:{e_end_letter}{r})")
        # AI (35): Cum Caught Errors Validated across all 40 client slots
        ws.cell(r, 35, f"=SUM({k_start_letter}{r}:{k_end_letter}{r})")

        # P (16): 10. Caught Errors today
        ws.cell(r, 16, f"=AI{r}" if is_first else f"=AI{r}-AI{r-1}")
        # R (18): 12. Missed Errors Uploaded today
        ws.cell(
            r,
            18,
            f"=AH{r}-AI{r}" if is_first else f"=(AH{r}-AH{r-1})-P{r}",
        )
        # Q (17): 11. Clean Records Uploaded today
        ws.cell(r, 17, f"=N{r}-P{r}-R{r}")
        # S (19): 13. Total Uploads today
        ws.cell(r, 19, f"=Q{r}+R{r}")

        # T (20): 14. Endorsements today
        if is_first:
            ws.cell(r, 20, "=0")
            ws.cell(r, 21, "=0")
        else:
            ws.cell(r, 20, f"=SUMIFS($Q${f_r}:Q{r-1},$A${f_r}:A{r-1},A{r}-INPUTS!$B$16)")
            ws.cell(r, 21, f"=SUMIFS($R${f_r}:R{r-1},$A${f_r}:A{r-1},A{r}-INPUTS!$B$16)")

        # V (22): 16. Awaiting Endorsement
        ws.cell(r, 22, f'=SUMIFS($S${f_r}:S{r},$A${f_r}:A{r},">"&(A{r}-INPUTS!$B$16))')
        # W (23): 17. Awaiting E-Card
        ws.cell(r, 23, f'=SUMIFS($T${f_r}:T{r},$A${f_r}:A{r},">"&(A{r}-INPUTS!$B$17))')
        # X (24): 18. Successful E-Cards Generated today
        ws.cell(r, 24, f"=SUMIFS($T${f_r}:T{r},$A${f_r}:A{r},A{r}-INPUTS!$B$17)")
        # Y (25): 19. Cumulative E-Cards
        ws.cell(r, 25, f"=X{r}" if is_first else f"=Y{r-1}+X{r}")
        # Z (26): 20. Remaining Unresolved Lives
        ws.cell(r, 26, f"=INPUTS!$D${CLIENT_TOTAL_ROW}-Y{r}")
        # AA (27): Pending HR Correction (Caught + Rejected awaiting return)
        ws.cell(
            r,
            27,
            f'=SUMIFS($P${f_r}:P{r},$A${f_r}:A{r},">"&(A{r}-INPUTS!$B$15))+SUMIFS($U${f_r}:U{r},$A${f_r}:A{r},">"&(A{r}-INPUTS!$B$15))',
        )
        # AB (28): Not Yet Arrived Lives
        ws.cell(
            r,
            28,
            f'=SUMIFS(INPUTS!$D${CLIENT_START_ROW}:$D${CLIENT_END_ROW},INPUTS!$E${CLIENT_START_ROW}:$E${CLIENT_END_ROW},">"&A{r},INPUTS!$I${CLIENT_START_ROW}:$I${CLIENT_END_ROW},1)',
        )
        # AC (29): Daily Contract Cost (INR)
        ws.cell(
            r,
            29,
            f"=IF(AND({use_hiring_expr}>0,C{r}=1,A{r}>={elig_dt},A{r}<=INPUTS!$B$7),{use_hiring_expr}*INPUTS!$F$11,0)",
        )
        # AD (30): Daily Capacity Utilisation %
        ws.cell(r, 30, f"=IF(M{r}>0,N{r}/M{r},0)")

        row_fill = ZEBRA_FILL if d_idx % 2 == 1 else None
        for col_i in range(1, 31):
            cell = ws.cell(r, col_i)
            cell.font = FORMULA_FONT
            cell.border = CELL_BORDER
            if row_fill:
                cell.fill = row_fill
            if col_i == 1:
                cell.number_format = "yyyy-mm-dd"
                cell.alignment = Alignment(horizontal="center")
            elif col_i == 2:
                cell.alignment = Alignment(horizontal="center")
            elif col_i in (3, 4, 5):
                cell.alignment = Alignment(horizontal="center")
                cell.number_format = "0"
            elif col_i == 29:
                cell.number_format = "#,##0"
            elif col_i == 30:
                cell.number_format = "0.0%"
            else:
                cell.number_format = "#,##0"

    # Summary / Snapshot Row (`tot_row`)
    ws.cell(tot_row, 1, "TOTAL / 1-APR SNAPSHOT")
    ws.cell(tot_row, 2, "")
    ws.cell(tot_row, 3, f"=SUM(C{f_r}:C{last_data_row})")
    ws.cell(tot_row, 4, f"=SUM(D{f_r}:D{last_data_row})")
    ws.cell(tot_row, 5, f"=SUM(E{f_r}:E{last_data_row})")
    ws.cell(tot_row, 6, f"=AVERAGE(F{f_r}:F{last_data_row})")
    for sum_col in (7, 8, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 24, 29):
        let = get_column_letter(sum_col)
        ws.cell(tot_row, sum_col, f"=SUM({let}{f_r}:{let}{last_data_row})")
    # Point-in-time snapshot metrics on Policy_Start_Date (last row / lookup on Policy_Start_Date)
    for snap_col in (9, 10, 15, 22, 23, 25, 26, 27, 28):
        let = get_column_letter(snap_col)
        ws.cell(tot_row, snap_col, f"=SUMIFS({let}{f_r}:{let}{last_data_row},$A${f_r}:$A${last_data_row},INPUTS!$B$6)")
    ws.cell(tot_row, 30, f"=IF(M{tot_row}>0,N{tot_row}/M{tot_row},0)")

    _style_range(ws, 1, tot_row, 30, tot_row, font=BOLD_FONT, fill=TOTAL_FILL, border=TOTAL_BORDER)
    for c_i in range(3, 30):
        ws.cell(tot_row, c_i).number_format = "#,##0"
    ws.cell(tot_row, 30).number_format = "0.0%"

    return {
        "title_row": title_row,
        "hdr_row": hdr_row,
        "first_row": f_r,
        "last_row": last_data_row,
        "tot_row": tot_row,
    }


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------
RECOMMENDED = {
    "contract_count": 4,
    "contract_decision_date": dt.date(2027, 3, 6),
    "automation": "Yes",
    "automation_request_date": dt.date(2027, 2, 15),
    "templates": {"A", "B", "C", "I", "W"},
    "template_dispatch": dt.date(2027, 2, 15),
}
AUTO_ON = 'INPUTS!$F$13="Yes"'


def _label(ws, r, c, text, bold=False):
    cell = ws.cell(r, c, text)
    cell.font = BOLD_FONT if bold else FORMULA_FONT
    return cell


def _input(ws, r, c, value, fmt=None):
    cell = ws.cell(r, c, value)
    cell.font = INPUT_FONT
    cell.fill = INPUT_FILL
    cell.border = CELL_BORDER
    if fmt:
        cell.number_format = fmt
    return cell


def build_inputs(wb, cfg):
    ws = wb.active
    ws.title = "INPUTS"
    ws["A1"] = "NOVA — RENEWAL RUSH 45K | INPUTS (blue cells are editable; everything else is a live formula)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "Model status:"
    ws["A2"].font = BOLD_FONT
    ws["B2"] = "=AUDIT_AND_RECONCILIATION!$B$3"
    ws["B2"].font = BOLD_FONT
    ws["A4"] = "GLOBAL OPERATING PARAMETERS"
    ws["E4"] = "LEVERS"
    ws["H4"] = "Valid insurers"
    for c in ("A4", "E4", "H4"):
        ws[c].font = SECTION_FONT

    g = [
        (5, "Start date (today)", cfg.start_date, "yyyy-mm-dd"),
        (6, "Policy start / e-card deadline", cfg.policy_start_date, "yyyy-mm-dd"),
        (7, "Contract billing end date", cfg.contract_billing_end_date, "yyyy-mm-dd"),
        (8, "Permanent associates", cfg.permanent_associates, "0"),
        (9, "Productivity per associate / working day", cfg.base_productivity, "#,##0"),
        (10, "Working days", "Mon–Sat", None),
        (11, "Sunday processing (Yes/No)", "No", None),
        (12, "Initial error rate", cfg.initial_error_rate, "0.0%"),
        (13, "Error detection rate (Nova catches)", cfg.error_detection_rate, "0.0%"),
        (14, "Error rate with HR template", cfg.hr_template_error_rate, "0.0%"),
        (15, "HR correction TAT (calendar days)", cfg.hr_correction_tat, "0"),
        (16, "Upload → endorsement TAT (calendar days)", cfg.endorsement_tat, "0"),
        (17, "Endorsement → e-card TAT (calendar days)", cfg.ecard_tat, "0"),
        (18, "Max HR template clients", cfg.hr_template_max_clients, "0"),
        (19, "Template lead time (days before arrival)", cfg.hr_template_min_lead_days, "0"),
        (20, "Last safe upload date (calc)", "=B6-B16-B17", "yyyy-mm-dd"),
    ]
    for r, lab, val, fmt in g:
        _label(ws, r, 1, lab)
        if isinstance(val, str) and val.startswith("="):
            c = ws.cell(r, 2, val)
            c.font = BOLD_FONT
            c.number_format = fmt
        else:
            _input(ws, r, 2, val, fmt)

    lv = [
        (5, "Contract associates hired (0–10)", RECOMMENDED["contract_count"], "0"),
        (6, "Contract hiring decision date", RECOMMENDED["contract_decision_date"], "yyyy-mm-dd"),
        (7, "Contract lead time (calendar days)", cfg.contract_lead_days, "0"),
        (8, "Ramp-up working days", cfg.contract_ramp_working_days, "0"),
        (9, "Ramp-up productivity", cfg.contract_ramp_multiplier, "0%"),
        (10, "Full productivity", cfg.contract_full_multiplier, "0%"),
        (11, "Contract cost / associate / working day (INR)", cfg.contract_daily_cost_inr, "#,##0"),
        (12, "Max contract associates", cfg.max_contract_associates, "0"),
        (13, "Bulk automation requested (Yes/No)", RECOMMENDED["automation"], None),
        (14, "Automation request date", RECOMMENDED["automation_request_date"], "yyyy-mm-dd"),
        (15, "Earliest automation build start", cfg.automation_earliest_build_start, "yyyy-mm-dd"),
        (16, "Automation build (Mon–Sat working days)", cfg.automation_build_working_days, "0"),
        (17, "Productivity once automation live", cfg.automation_productivity, "#,##0"),
    ]
    for r, lab, val, fmt in lv:
        _label(ws, r, 5, lab)
        _input(ws, r, 6, val, fmt)
    for i, ins in enumerate(cfg.valid_insurers):
        _input(ws, 5 + i, 8, ins)

    dv_yn = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True)
    ws.add_data_validation(dv_yn)
    dv_yn.add("B11")
    dv_yn.add("F13")
    dv_yn.add(f"J{CLIENT_START_ROW}:J{CLIENT_END_ROW}")
    dv_ins = DataValidation(type="list", formula1="=$H$5:$H$8", allow_blank=True)
    ws.add_data_validation(dv_ins)
    dv_ins.add(f"F{CLIENT_START_ROW}:F{CLIENT_END_ROW}")

    ws.cell(23, 1, "CLIENT SCHEDULE — 40 slots (25 used). Add a client by filling a blank row; clear a row to remove it.").font = SECTION_FONT
    hdr = ["Order", "Client ID", "Client name", "Lives", "Data arrival", "Insurer", "Weekday", "", "Valid row",
           "HR template? (Yes/No)", "Template dispatch date", "Errors (active plan)", "Caught (active plan)",
           "Template eligible", "Effective error rate", "Errors @ initial rate", "Caught @ initial rate", "Same-day queue offset"]
    for i, h in enumerate(hdr, start=1):
        c = ws.cell(25, i, h)
        c.font = WHITE_BOLD
        c.fill = NAVY_FILL
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    ws.row_dimensions[25].height = 42

    for i in range(NUM_SLOTS):
        r = CLIENT_START_ROW + i
        cl = cfg.clients[i] if i < len(cfg.clients) else None
        _input(ws, r, 1, cl.arrival_order if cl else None, "0")
        _input(ws, r, 2, cl.client_id if cl else None)
        _input(ws, r, 3, cl.client_name if cl else None)
        _input(ws, r, 4, cl.lives if cl else None, "#,##0")
        _input(ws, r, 5, cl.arrival_date if cl else None, "yyyy-mm-dd")
        _input(ws, r, 6, cl.insurer if cl else None)
        sel = cl is not None and cl.client_id in RECOMMENDED["templates"]
        _input(ws, r, 10, "Yes" if sel else ("No" if cl else None))
        _input(ws, r, 11, RECOMMENDED["template_dispatch"] if sel else None, "yyyy-mm-dd")
        f = {
            7: f'=IF(ISNUMBER(E{r}),TEXT(E{r},"ddd"),"")',
            9: f'=IF(AND(TRIM(B{r}&"")<>"",ISNUMBER(D{r}),ISNUMBER(E{r})),IF(D{r}>0,1,0),0)',
            14: f'=IF(AND(I{r}=1,J{r}="Yes",IF(K{r}="",$B$5,K{r})>=$B$5,E{r}-IF(K{r}="",$B$5,K{r})>=$B$19),1,0)',
            15: f"=IF(N{r}=1,$B$14,$B$12)",
            12: f"=IF(I{r}=1,ROUND(D{r}*O{r},0),0)",
            13: f"=ROUND(L{r}*$B$13,0)",
            16: f"=IF(I{r}=1,ROUND(D{r}*$B$12,0),0)",
            17: f"=ROUND(P{r}*$B$13,0)",
            18: "=0" if i == 0 else f"=SUMIFS($D${CLIENT_START_ROW}:D{r-1},$E${CLIENT_START_ROW}:E{r-1},E{r},$I${CLIENT_START_ROW}:I{r-1},1)",
        }
        for col, formula in f.items():
            c = ws.cell(r, col, formula)
            c.font = FORMULA_FONT
            c.border = CELL_BORDER
            c.number_format = "0.0%" if col == 15 else "#,##0"
    t = CLIENT_TOTAL_ROW
    ws.cell(t, 2, "TOTAL").font = BOLD_FONT
    for col in ("D", "I", "L", "M", "N", "P", "Q"):
        c = ws[f"{col}{t}"]
        c.value = f"=SUMIFS({col}{CLIENT_START_ROW}:{col}{CLIENT_END_ROW},$I${CLIENT_START_ROW}:$I${CLIENT_END_ROW},1)" if col != "I" else f"=SUM(I{CLIENT_START_ROW}:I{CLIENT_END_ROW})"
        c.font = BOLD_FONT
        c.fill = TOTAL_FILL
        c.border = TOTAL_BORDER
        c.number_format = "#,##0"
    ws.cell(t + 2, 1, "Notes: corrected records are assumed clean on re-validation (ASM-03). Same-day queue order = HR returns first, then new clients in table row order (ASM-05). Rounding: errors = ROUND(lives × rate), caught = ROUND(errors × detection); multi-day splits via QUOTIENT (ASM-06).").font = FORMULA_FONT

    widths = {"A": 40, "B": 14, "C": 14, "D": 10, "E": 42, "F": 13, "G": 9, "H": 11, "I": 8}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v
    for k in "JKLMNOPQR":
        ws.column_dimensions[k].width = 13
    ws.freeze_panes = "A5"


def build_daily(wb):
    ws = wb.create_sheet("DAILY_ENGINE")
    ws["A1"] = "DAILY ENGINE — ACTIVE PLAN (uses every lever exactly as set on INPUTS). Columns 1–20 = required daily metrics; helper columns AJ+ = FIFO client-cohort ledger."
    ws["A1"].font = TITLE_FONT
    meta = _write_engine_block(ws, 2, "Active plan (INPUTS levers)", "INPUTS!$F$5", "INPUTS!$F$6", True, AUTO_ON, "INPUTS!$F$14")
    ws.freeze_panes = "C4"
    ws.column_dimensions["A"].width = 12
    for col in range(2, 31):
        ws.column_dimensions[get_column_letter(col)].width = 12
    ws.row_dimensions[3].height = 45
    return meta


SCEN = [
    ("1 Baseline", "0", False, "FALSE"),
    ("2 Hiring only", "INPUTS!$F$5", False, "FALSE"),
    ("3 HR template only", "0", True, "FALSE"),
    ("4 Automation only", "0", False, "TRUE"),
    ("5 Hiring + HR template", "INPUTS!$F$5", True, "FALSE"),
    ("6 Hiring + automation", "INPUTS!$F$5", False, "TRUE"),
    ("7 HR template + automation", "0", True, "TRUE"),
    ("8 Combined strategy", "INPUTS!$F$5", True, "TRUE"),
    ("9 Combined, hiring decided 5 days later", "INPUTS!$F$5", True, "TRUE"),
]


def build_scenarios(wb):
    ws = wb.create_sheet("SCENARIOS")
    ws["A1"] = "SCENARIOS — 8 required scenarios + 5-day hiring delay. Every block below is the same live formula engine; levers come from INPUTS."
    ws["A1"].font = TITLE_FONT
    hdr = ["Scenario", "Hiring", "HR templates", "Automation", "E-cards by 1 Apr", "Missed lives", "Coverage %",
           "Lives saved vs baseline", "Contract cost (INR)", "Cost per extra life (INR)", "Backlog on 1 Apr", "Block starts row"]
    for i, h in enumerate(hdr, start=1):
        c = ws.cell(3, i, h)
        c.font = WHITE_BOLD
        c.fill = NAVY_FILL
        c.alignment = Alignment(wrap_text=True, horizontal="center")
    metas = {}
    start = 16
    for idx, (name, hire, tpl, auto) in enumerate(SCEN):
        dec = "(INPUTS!$F$6+5)" if name.startswith("9") else "INPUTS!$F$6"
        m = _write_engine_block(ws, start, name, hire, dec, tpl, auto, "INPUTS!$F$14", include_helper_headers=False)
        metas[name] = m
        r = 4 + idx
        t = m["tot_row"]
        ws.cell(r, 1, name)
        ws.cell(r, 2, f'=IF({hire}>0,{hire}&" from "&TEXT({dec}+INPUTS!$F$7,"dd-mmm"),"No")')
        ws.cell(r, 3, "Selected on INPUTS" if tpl else "No")
        ws.cell(r, 4, f'=IF(AND({auto},ISNUMBER(INPUTS!$F$14)),"Requested "&TEXT(INPUTS!$F$14,"dd-mmm"),"No")')
        ws.cell(r, 5, f"=Y{t}")
        ws.cell(r, 6, f"=INPUTS!$D${CLIENT_TOTAL_ROW}-E{r}")
        ws.cell(r, 7, f"=IF(INPUTS!$D${CLIENT_TOTAL_ROW}>0,E{r}/INPUTS!$D${CLIENT_TOTAL_ROW},0)")
        ws.cell(r, 8, f"=E{r}-$E$4")
        ws.cell(r, 9, f"=AC{t}")
        ws.cell(r, 10, f'=IF(AND(I{r}>0,H{r}>0),I{r}/H{r},"—")')
        ws.cell(r, 11, f"=O{t}")
        ws.cell(r, 12, start)
        for col in range(1, 13):
            c = ws.cell(r, col)
            c.border = CELL_BORDER
            c.font = BOLD_FONT if name.startswith("8") else FORMULA_FONT
            c.number_format = "0.00%" if col == 7 else "#,##0"
        start = m["tot_row"] + 3
    ws.column_dimensions["A"].width = 38
    for k in "BCD":
        ws.column_dimensions[k].width = 20
    for col in range(5, 31):
        ws.column_dimensions[get_column_letter(col)].width = 13
    return metas


def build_decisions(wb, metas):
    ws = wb.create_sheet("DECISION_ANALYSIS")
    ws["A1"] = "DECISION ANALYSIS — all values live (change INPUTS and these update)"
    ws["A1"].font = TITLE_FONT
    S = "SCENARIOS!"
    row = {n: 4 + i for i, (n, *_r) in enumerate(SCEN)}

    def sc(name, col):
        return f"{S}${col}${row[name]}"

    W = '"0000001"'  # Sunday-only weekend
    lines = [
        ("DECISION 1 — CONTRACT HIRING", None, None),
        ("Contract associates", "=INPUTS!F5", "0"),
        ("Hiring decision date", "=INPUTS!F6", "ddd dd-mmm-yyyy"),
        ("Eligible calendar date (decision + lead)", "=INPUTS!F6+INPUTS!F7", "ddd dd-mmm-yyyy"),
        ("First productive working day", f"=WORKDAY.INTL(B6-1,1,{W})", "ddd dd-mmm-yyyy"),
        ("Last ramp-up day (50%)", f"=WORKDAY.INTL(B6-1,INPUTS!F8,{W})", "ddd dd-mmm-yyyy"),
        ("First full-productivity day", f"=WORKDAY.INTL(B6-1,INPUTS!F8+1,{W})", "ddd dd-mmm-yyyy"),
        ("Billed working days per associate (to 31 Mar)", f"=IF(INPUTS!F5>0,MAX(0,NETWORKDAYS.INTL(B6,INPUTS!B7,{W})),0)", "0"),
        ("Total contract cost (INR)", "=INPUTS!F5*B10*INPUTS!F11", "#,##0"),
        ("Daily capacity added at full productivity (pre-automation)", "=INPUTS!F5*INPUTS!B9", "#,##0"),
        ("Daily capacity added at full productivity (automation live)", "=INPUTS!F5*INPUTS!F17", "#,##0"),
        ("Lives saved by hiring inside combined plan (8 vs 7)", f"={sc('8 Combined strategy','E')}-{sc('7 HR template + automation','E')}", "#,##0"),
        ("Cost per additional life saved (INR)", '=IF(B14>0,B11/B14,"—")', "#,##0"),
        ("Hiring-only lives saved vs baseline (2 vs 1)", f"={sc('2 Hiring only','H')}", "#,##0"),
        ("5-DAY DELAY: e-cards if decided 5 days later", f"={sc('9 Combined, hiring decided 5 days later','E')}", "#,##0"),
        ("5-DAY DELAY: extra lives missed vs on-time plan", f"={sc('8 Combined strategy','E')}-B17", "#,##0"),
        ("5-DAY DELAY: contract cost (INR)", f"={sc('9 Combined, hiring decided 5 days later','I')}", "#,##0"),
        ("Recommendation", '=IF(B14>0,"Hire "&INPUTS!F5&" on "&TEXT(INPUTS!F6,"dd-mmm")&": saves "&TEXT(B14,"#,##0")&" lives at INR "&TEXT(B15,"#,##0")&"/life","Hiring adds no lives under current inputs — do not hire")', None),
        ("", None, None),
        ("DECISION 3 — BULK AUTOMATION", None, None),
        ("Request date", "=INPUTS!F14", "ddd dd-mmm-yyyy"),
        ("Build start (later of request / earliest)", f"=WORKDAY.INTL(MAX(INPUTS!F14,INPUTS!F15)-1,1,{W})", "ddd dd-mmm-yyyy"),
        ("Last build day (10 Mon–Sat days)", f"=WORKDAY.INTL(B24-1,INPUTS!F16,{W})", "ddd dd-mmm-yyyy"),
        ("First live day at automated productivity", f"=WORKDAY.INTL(B25,1,{W})", "ddd dd-mmm-yyyy"),
        ("Permanent capacity uplift per working day", "=INPUTS!B8*(INPUTS!F17-INPUTS!B9)", "#,##0"),
        ("Automation-only lives saved vs baseline (4 vs 1)", f"={sc('4 Automation only','H')}", "#,##0"),
        ("Automation lives saved inside combined plan (8 vs 5)", f"={sc('8 Combined strategy','E')}-{sc('5 Hiring + HR template','E')}", "#,##0"),
        ("Hiring + automation vs hiring only (6 vs 2)", f"={sc('6 Hiring + automation','E')}-{sc('2 Hiring only','E')}", "#,##0"),
        ("Note", "50% productivity uplift ≠ 50% more e-cards: only records processed before 27 Mar count.", None),
        ("", None, None),
        ("DECISION 2 — HR VALIDATION TEMPLATE", None, None),
        ("Templates selected (max 5)", f"=COUNTIF(INPUTS!J{CLIENT_START_ROW}:J{CLIENT_END_ROW},\"Yes\")", "0"),
        ("Of which eligible (sent ≥ 7 days before arrival)", f"=INPUTS!N{CLIENT_TOTAL_ROW}", "0"),
        ("Initial errors avoided (eligible clients)", f"=INPUTS!P{CLIENT_TOTAL_ROW}-INPUTS!L{CLIENT_TOTAL_ROW}", "#,##0"),
        ("Lives saved by templates inside combined plan (8 vs 6)", f"={sc('8 Combined strategy','E')}-{sc('6 Hiring + automation','E')}", "#,##0"),
        ("Template-only lives saved vs baseline (3 vs 1)", f"={sc('3 HR template only','H')}", "#,##0"),
        ("", None, None),
        ("FINAL — ACTIVE PLAN", None, None),
        ("E-cards active by deadline", f"=DAILY_ENGINE!Y{50}", "#,##0"),
        ("Lives missing an e-card", f"=INPUTS!D{CLIENT_TOTAL_ROW}-B41", "#,##0"),
        ("Coverage", f"=IF(INPUTS!D{CLIENT_TOTAL_ROW}>0,B41/INPUTS!D{CLIENT_TOTAL_ROW},0)", "0.00%"),
    ]
    for i, (lab, f, fmt) in enumerate(lines, start=3):
        a = ws.cell(i, 1, lab)
        a.font = SECTION_FONT if f is None and lab else FORMULA_FONT
        if f is not None:
            b = ws.cell(i, 2, f)
            b.font = BOLD_FONT
            b.border = CELL_BORDER
            if fmt:
                b.number_format = fmt
    # Client template evaluation table (live)
    ws["D3"] = "HR TEMPLATE — CLIENT EVALUATION (live)"
    ws["D3"].font = SECTION_FONT
    th = ["Client", "Lives", "Arrival", "Latest dispatch", "Eligible if sent today", "Selected", "Dispatch", "Errors @15%", "Errors @6%", "Errors avoided", "Status"]
    for j, h in enumerate(th):
        c = ws.cell(4, 4 + j, h)
        c.font = WHITE_BOLD
        c.fill = NAVY_FILL
        c.alignment = Alignment(wrap_text=True)
    for i in range(NUM_SLOTS):
        r, s = 5 + i, CLIENT_START_ROW + i
        vals = [f'=IF(INPUTS!I{s}=1,INPUTS!B{s},"")', f'=IF(INPUTS!I{s}=1,INPUTS!D{s},"")', f'=IF(INPUTS!I{s}=1,INPUTS!E{s},"")',
                f'=IF(INPUTS!I{s}=1,INPUTS!E{s}-INPUTS!$B$19,"")', f'=IF(INPUTS!I{s}=1,IF(INPUTS!E{s}-INPUTS!$B$19>=INPUTS!$B$5,"Yes","No"),"")',
                f'=IF(INPUTS!I{s}=1,INPUTS!J{s},"")', f'=IF(AND(INPUTS!I{s}=1,INPUTS!J{s}="Yes"),IF(INPUTS!K{s}="",INPUTS!$B$5,INPUTS!K{s}),"")',
                f'=IF(INPUTS!I{s}=1,INPUTS!P{s},"")', f'=IF(INPUTS!I{s}=1,ROUND(INPUTS!D{s}*INPUTS!$B$14,0),"")',
                f'=IF(INPUTS!I{s}=1,INPUTS!P{s}-INPUTS!L{s},"")',
                f'=IF(INPUTS!I{s}<>1,"",IF(INPUTS!J{s}<>"Yes","Not selected",IF(INPUTS!N{s}=1,"Selected – 6% applies","Selected but INELIGIBLE – 15% applies")))']
        for j, v in enumerate(vals):
            c = ws.cell(r, 4 + j, v)
            c.font = FORMULA_FONT
            c.number_format = "dd-mmm" if j in (2, 3, 6) else "#,##0"
    ws.column_dimensions["A"].width = 58
    ws.column_dimensions["B"].width = 22
    for k in "DEFGHIJKLMN":
        ws.column_dimensions[k].width = 12
    ws.column_dimensions["N"].width = 34


def build_dashboard(wb, daily_meta):
    from openpyxl.chart import LineChart, Reference

    ws = wb.create_sheet("EXECUTIVE_DASHBOARD")
    ws["A1"] = "EXECUTIVE DASHBOARD — active plan (live)"
    ws["A1"].font = TITLE_FONT
    t = daily_meta["tot_row"]
    D = "DAILY_ENGINE!"
    kpis = [
        ("Total lives", f"=INPUTS!D{CLIENT_TOTAL_ROW}", "#,##0"),
        ("E-cards active by deadline", f"={D}Y{t}", "#,##0"),
        ("Missing e-cards", f"=B4-B5", "#,##0"),
        ("Coverage", "=IF(B4>0,B5/B4,0)", "0.00%"),
        ("Validation backlog on deadline", f"={D}O{t}", "#,##0"),
        ("Pending HR correction on deadline", f"={D}AA{t}", "#,##0"),
        ("Pending insurer endorsement on deadline", f"={D}V{t}", "#,##0"),
        ("Pending e-card generation on deadline", f"={D}W{t}", "#,##0"),
        ("Avg capacity utilisation (working days)", f"=IF({D}M{t}>0,{D}N{t}/{D}M{t},0)", "0.0%"),
        ("Peak validation backlog", f"=MAX({D}O{daily_meta['first_row']}:O{daily_meta['last_row']})", "#,##0"),
        ("Contract cost (INR)", f"={D}AC{t}", "#,##0"),
        ("Main bottleneck", f'=IF(B8>0,"Validation capacity after the A/B/C surge (18–27 Mar)",IF(B10>0,"Late rework/uploads after 27 Mar (insurer 4+1 day TAT cannot be beaten)","None"))', None),
        ("Model checks", "=AUDIT_AND_RECONCILIATION!B3", None),
    ]
    for i, (lab, f, fmt) in enumerate(kpis, start=4):
        ws.cell(i, 1, lab).font = BOLD_FONT
        c = ws.cell(i, 2, f)
        c.font = KPI_VAL_FONT
        c.fill = CARD_FILL
        c.border = CELL_BORDER
        if fmt:
            c.number_format = fmt
    ws["D3"] = "SCENARIO COMPARISON"
    ws["D3"].font = SECTION_FONT
    for j, h in enumerate(["Scenario", "E-cards", "Missed", "Coverage", "Cost (INR)"]):
        c = ws.cell(4, 4 + j, h)
        c.font = WHITE_BOLD
        c.fill = NAVY_FILL
    for i in range(len(SCEN)):
        r, s = 5 + i, 4 + i
        for j, col in enumerate("AEFGI"):
            c = ws.cell(r, 4 + j, f"=SCENARIOS!{col}{s}")
            c.number_format = "0.00%" if col == "G" else "#,##0"
            c.border = CELL_BORDER
    ch = LineChart()
    ch.title = "Validation backlog vs cumulative e-cards (active plan)"
    ch.height, ch.width = 9, 24
    fr, lr = daily_meta["first_row"], daily_meta["last_row"]
    ds = wb["DAILY_ENGINE"]
    for col in (15, 25):
        ch.add_data(Reference(ds, min_col=col, min_row=daily_meta["hdr_row"], max_row=lr), titles_from_data=True)
    ch.set_categories(Reference(ds, min_col=1, min_row=fr, max_row=lr))
    ws.add_chart(ch, "A20")
    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 40
    ws.column_dimensions["D"].width = 38
    for k in "EFGH":
        ws.column_dimensions[k].width = 13


def build_audit(wb, daily_meta):
    ws = wb.create_sheet("AUDIT_AND_RECONCILIATION")
    ws["A1"] = "AUDIT & RECONCILIATION — live PASS/FAIL checks"
    ws["A1"].font = TITLE_FONT
    ws["A3"] = "OVERALL MODEL STATUS"
    ws["A3"].font = BOLD_FONT
    fr, lr, t = daily_meta["first_row"], daily_meta["last_row"], daily_meta["tot_row"]
    D = "DAILY_ENGINE!"
    rng = lambda c: f"{D}{c}{fr}:{c}{lr}"  # noqa: E731
    cs, ce = CLIENT_START_ROW, CLIENT_END_ROW
    B = f"INPUTS!B{cs}:B{ce}"
    checks = [
        ("INPUT: at least one valid client", f"=INPUTS!I{CLIENT_TOTAL_ROW}>0"),
        ("INPUT: no duplicate client IDs", f'=SUMPRODUCT(({B}<>"")*(COUNTIF({B},{B})>1))=0'),
        ("INPUT: no negative lives", f'=COUNTIF(INPUTS!D{cs}:D{ce},"<0")=0'),
        ("INPUT: every listed client has a valid arrival date ≥ start", f'=SUMPRODUCT(({B}<>"")*(NOT(ISNUMBER(INPUTS!E{cs}:E{ce}))))+COUNTIFS(INPUTS!E{cs}:E{ce},"<"&INPUTS!B5)=0'),
        ("INPUT: every insurer is valid", f'=SUMPRODUCT(({B}<>"")*ISNA(MATCH(INPUTS!F{cs}:F{ce},INPUTS!H5:H8,0)))=0'),
        ("INPUT: rates between 0% and 100%", "=AND(INPUTS!B12>=0,INPUTS!B12<=1,INPUTS!B13>=0,INPUTS!B13<=1,INPUTS!B14>=0,INPUTS!B14<=1)"),
        ("INPUT: TATs ≥ 1 day (endorse, HR); e-card ≥ 0", "=AND(INPUTS!B15>=1,INPUTS!B16>=1,INPUTS!B17>=0)"),
        ("INPUT: productivity / staff non-negative", "=AND(INPUTS!B8>=0,INPUTS!B9>=0,INPUTS!F17>=0)"),
        ("LEVER: contract associates within 0–max", "=AND(INPUTS!F5>=0,INPUTS!F5<=INPUTS!F12)"),
        ("LEVER: decision dates not before start", "=AND(INPUTS!F6>=INPUTS!B5,OR(INPUTS!F13<>\"Yes\",INPUTS!F14>=INPUTS!B5))"),
        ("LEVER: HR templates ≤ max", f'=COUNTIF(INPUTS!J{cs}:J{ce},"Yes")<=INPUTS!B18'),
        ("LEVER: every selected template is eligible (else 15% applies)", f'=COUNTIF(INPUTS!J{cs}:J{ce},"Yes")=INPUTS!N{CLIENT_TOTAL_ROW}'),
        ("QUEUE: opening + arrivals + returns = validated + closing (every day)", f"=SUMPRODUCT(ABS({rng('I')}+{rng('G')}+{rng('H')}-{rng('N')}-{rng('O')}))=0"),
        ("QUEUE: opening backlog = prior day closing", f"=SUMPRODUCT(ABS({D}I{fr+1}:I{lr}-{D}O{fr}:O{lr-1}))=0"),
        ("QUEUE: validated never exceeds capacity", f"=SUMPRODUCT(--({rng('N')}>{rng('M')}))=0"),
        ("SPLIT: validated = caught + clean + missed", f"={D}N{t}={D}P{t}+{D}Q{t}+{D}R{t}"),
        ("UPLOAD: uploads = endorsed + rejected + awaiting endorsement", f"={D}S{t}={D}T{t}+{D}U{t}+{D}V{t}"),
        ("REJECTION: rejected records never e-carded (e-cards ≤ clean uploads)", f"={D}Y{t}<={D}Q{t}"),
        ("E-CARD: e-cards + awaiting e-card = endorsements", f"={D}Y{t}+{D}W{t}={D}T{t}"),
        ("LIVES: not-arrived + backlog + HR + endorse + e-card pending + e-carded = total", f"={D}AB{t}+{D}O{t}+{D}AA{t}+{D}V{t}+{D}W{t}+{D}Y{t}=INPUTS!D{CLIENT_TOTAL_ROW}"),
        ("LIVES: e-carded + unresolved = total", f"={D}Y{t}+{D}Z{t}=INPUTS!D{CLIENT_TOTAL_ROW}"),
        ("ROUNDING: errors ≤ lives and caught ≤ errors (all clients)", f"=SUMPRODUCT(--(INPUTS!L{cs}:L{ce}>INPUTS!D{cs}:D{ce}+0))+SUMPRODUCT(--(INPUTS!M{cs}:M{ce}>INPUTS!L{cs}:L{ce}))=0"),
        ("ROUNDING: cumulative errors validated ≤ total errors", f"=MAX({rng('AH')})<=INPUTS!L{CLIENT_TOTAL_ROW}"),
        ("NON-NEGATIVE: no negative daily counts", f"=COUNTIF({D}G{fr}:AC{lr},\"<0\")=0"),
        ("FORMULAS: no Excel errors in DAILY_ENGINE", f"=SUMPRODUCT(--ISERROR({D}A{fr}:AI{lr}))=0"),
        ("FORMULAS: no Excel errors in SCENARIOS summary", "=SUMPRODUCT(--ISERROR(SCENARIOS!A4:L12))=0"),
    ]
    ws["A5"], ws["B5"], ws["C5"] = "Check", "Result", "Status"
    for c in ("A5", "B5", "C5"):
        ws[c].font = WHITE_BOLD
        ws[c].fill = NAVY_FILL
    for i, (lab, f) in enumerate(checks, start=6):
        ws.cell(i, 1, lab).font = FORMULA_FONT
        ws.cell(i, 2, f).font = FORMULA_FONT
        s = ws.cell(i, 3, f'=IF(ISERROR(B{i}),"FAIL",IF(B{i},"PASS","FAIL"))')
        s.font = BOLD_FONT
    last = 5 + len(checks)
    ws["B3"] = f'=IF(COUNTIF(C6:C{last},"FAIL")=0,"ALL {len(checks)} CHECKS PASS",COUNTIF(C6:C{last},"FAIL")&" CHECK(S) FAILING — see AUDIT sheet")'
    ws["B3"].font = KPI_VAL_FONT
    ref = last + 2
    ws.cell(ref, 1, "Python cross-check at DEFAULT inputs (static reference from 02_Calculation_Engine; differences only expected after you edit inputs)").font = SECTION_FONT
    from openpyxl.formatting.rule import CellIsRule
    ws.conditional_formatting.add(f"C6:C{last}", CellIsRule(operator="equal", formula=['"PASS"'], fill=PASS_FILL))
    ws.conditional_formatting.add(f"C6:C{last}", CellIsRule(operator="equal", formula=['"FAIL"'], fill=PatternFill("solid", fgColor="F8D7DA")))
    ws.column_dimensions["A"].width = 78
    ws.column_dimensions["B"].width = 34
    ws.column_dimensions["C"].width = 12
    return ref


def add_python_reference(wb, ref_row):
    import csv as _csv
    ws = wb["AUDIT_AND_RECONCILIATION"]
    p = Path(__file__).resolve().parents[1] / "04_Scenario_Analysis" / "scenarios.csv"
    rows = list(_csv.DictReader(p.open(encoding="utf-8")))
    ws.cell(ref_row + 1, 1, "Scenario").font = HEADER_FONT
    ws.cell(ref_row + 1, 2, "Python e-cards").font = HEADER_FONT
    ws.cell(ref_row + 1, 3, "Excel e-cards").font = HEADER_FONT
    ws.cell(ref_row + 1, 4, "Match?").font = HEADER_FONT
    for i, r in enumerate(rows):
        rr = ref_row + 2 + i
        ws.cell(rr, 1, r["scenario"])
        ws.cell(rr, 2, int(r["ecards_1_apr"])).number_format = "#,##0"
        ws.cell(rr, 3, f"=SCENARIOS!E{4 + i}").number_format = "#,##0"
        ws.cell(rr, 4, f'=IF(B{rr}=C{rr},"MATCH","DIFFERS (inputs edited?)")')


def main():
    cfg = load_default_config()
    wb = openpyxl.Workbook()
    build_inputs(wb, cfg)
    dm = build_daily(wb)
    metas = build_scenarios(wb)
    build_decisions(wb, metas)
    build_dashboard(wb, dm)
    ref = build_audit(wb, dm)
    add_python_reference(wb, ref)
    assert dm["tot_row"] == 50, dm
    out = Path(__file__).resolve().parent / "Nova_Renewal_Rush_45K.xlsx"
    wb.save(out)
    print("saved", out, dm)


if __name__ == "__main__":
    main()
