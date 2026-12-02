"""
Live Excel verification via Microsoft Excel COM:
1. Opens Nova_Renewal_Rush_45K.xlsx in real Excel, full recalculation.
2. Compares all 20 daily metrics (46 days) of DAILY_ENGINE with the Python engine (exact integers).
3. Compares all 9 scenario totals with Python.
4. Mutates inputs in Excel (sensitivity cases + multi-change), recalculates, compares with Python, restores.
5. Confirms all audit checks PASS, then saves the workbook (cached values) with formulas intact.
Writes 09_Test_Results/EXCEL_VERIFICATION_RESULTS.json.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "02_Calculation_Engine"))
sys.path.insert(0, str(ROOT / "04_Scenario_Analysis"))

import win32com.client as win32  # noqa: E402

from nova_engine import load_default_config, run_simulation  # noqa: E402
from optimiser import make_scenario_config  # noqa: E402

XL = ROOT / "03_Excel_Capacity_Model" / "Nova_Renewal_Rush_45K.xlsx"
COLS = {  # DAILY_ENGINE column -> python field
    "G": "new_records_arriving", "H": "corrected_records_returning", "J": "total_available_records",
    "I": "opening_backlog", "K": "permanent_capacity", "L": "contract_capacity", "M": "total_validation_capacity",
    "N": "records_validated", "O": "closing_backlog", "P": "caught_errors", "Q": "clean_records_uploaded",
    "R": "missed_errors_uploaded", "S": "total_insurer_uploads", "T": "insurer_endorsements",
    "U": "insurer_rejections", "V": "records_awaiting_endorsement", "W": "records_awaiting_ecard",
    "X": "successful_ecards_generated", "Y": "cumulative_successful_ecards", "Z": "remaining_unresolved_lives",
    "AA": "pending_hr_total", "AB": "not_yet_arrived_lives", "AC": "daily_contract_cost_inr",
}
TPL = ["A", "B", "C", "I", "W"]
D = dt.date


def plan_cfg(base, **over):
    kw = dict(contract_count=4, contract_decision_date=D(2027, 3, 6), template_client_ids=TPL,
              automation_enabled=True, automation_request_date=D(2027, 2, 15))
    kw.update(over)
    return make_scenario_config(base, **kw)


def read_daily(ws):
    rows = []
    for r in range(4, 50):
        rows.append({f: int(round(ws.Range(f"{c}{r}").Value or 0)) for c, f in COLS.items()})
    return rows


def compare(ws, sim):
    mism = []
    xl = read_daily(ws)
    for i, (xr, pr) in enumerate(zip(xl, sim.daily_rows)):
        for f, v in xr.items():
            if getattr(pr, f) != v:
                mism.append((str(pr.date), f, getattr(pr, f), v))
    return mism


def main():
    base = load_default_config()
    excel = win32.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    res = {"tests": []}
    try:
        wb = excel.Workbooks.Open(str(XL))
        excel.CalculateFull()
        inp, de, sc, au = (wb.Worksheets(n) for n in ("INPUTS", "DAILY_ENGINE", "SCENARIOS", "AUDIT_AND_RECONCILIATION"))

        def check(name, cfg_py):
            excel.CalculateFull()
            sim = run_simulation(cfg_py, validate_inputs=False)
            mm = compare(de, sim)
            status = au.Range("B3").Value
            ok = not mm and str(status).startswith("ALL")
            res["tests"].append({"test": name, "python_ecards": sim.ecards_on_policy_start,
                                 "excel_ecards": int(de.Range("Y50").Value), "daily_mismatches": len(mm),
                                 "first_mismatches": mm[:5], "audit_status": status, "result": "PASS" if ok else "FAIL"})
            print(name, "PASS" if ok else "FAIL", sim.ecards_on_policy_start, de.Range("Y50").Value, status, mm[:3])

        # Formula presence check
        n_formula_cells = int(excel.WorksheetFunction.CountA(de.Range("A4:AI49")))
        has_formulas = all(de.Range(f"{c}20").HasFormula for c in COLS)
        res["formula_presence"] = {"daily_cells_nonblank": n_formula_cells, "all_metric_cells_are_formulas": bool(has_formulas)}

        check("Default inputs (recommended combined plan)", plan_cfg(base))

        # Scenario totals vs Python
        import csv
        py = list(csv.DictReader((ROOT / "04_Scenario_Analysis" / "scenarios.csv").open(encoding="utf-8")))
        scen_ok = []
        for i, r in enumerate(py):
            xv = int(sc.Range(f"E{4 + i}").Value)
            scen_ok.append({"scenario": r["scenario"], "python": int(r["ecards_1_apr"]), "excel": xv,
                            "match": xv == int(r["ecards_1_apr"])})
        res["scenarios"] = scen_ok
        print("scenarios match:", all(s["match"] for s in scen_ok))

        # Sensitivity mutations (Excel cell, new value, python mutation)
        def mutate(name, cells, py_mut):
            old = {c: inp.Range(c).Value2 for c in cells}
            for c, v in cells.items():
                if isinstance(v, str) and v.startswith("2027-"):
                    d_obj = dt.date.fromisoformat(v)
                    v = (d_obj - dt.date(1899, 12, 30)).days
                inp.Range(c).Value2 = v
            cfg = plan_cfg(base)
            py_mut(cfg)
            check(name, cfg)
            for c, v in old.items():
                inp.Range(c).Value2 = v

        def setattr_(k, v):
            return lambda c: setattr(c, k, v)

        def client(cid, **kv):
            def f(c):
                for cl in c.clients:
                    if cl.client_id == cid:
                        for k, v in kv.items():
                            setattr(cl, k, v)
            return f

        # client rows: A is row 26+22=48
        mutate("Permanent associates 6→8", {"B8": 8}, setattr_("permanent_associates", 8))
        mutate("Productivity 300→250", {"B9": 250}, setattr_("base_productivity", 250))
        mutate("Initial error 15%→20%", {"B12": 0.20}, setattr_("initial_error_rate", 0.20))
        mutate("Detection 80%→90%", {"B13": 0.90}, setattr_("error_detection_rate", 0.90))
        mutate("Endorsement TAT 4→3", {"B16": 3}, setattr_("endorsement_tat", 3))
        mutate("HR correction TAT 3→2", {"B15": 2}, setattr_("hr_correction_tat", 2))
        mutate("Contract associates 4→5", {"F5": 5}, setattr_("contract_count", 5))
        mutate("Automation productivity 450→500", {"F17": 500}, setattr_("automation_productivity", 500))
        mutate("Client A lives 12,000→13,000", {"D48": 13000}, client("A", lives=13000))
        mutate("Client A arrival 18→19 Mar", {"E48": "2027-03-19"}, client("A", arrival_date=D(2027, 3, 19)))
        mutate("HR template error 6%→8%", {"B14": 0.08}, setattr_("hr_template_error_rate", 0.08))
        mutate("Automation off", {"F13": "No"}, lambda c: (setattr(c, "automation_enabled", False), setattr(c, "automation_request_date", None)))
        mutate("Hiring decision on Tue 16 Feb (Sunday productive start)", {"F6": "2027-02-16"}, setattr_("contract_decision_date", D(2027, 2, 16)))
        mutate("Automation requested Sun 7 Mar", {"F14": "2027-03-07"}, setattr_("automation_request_date", D(2027, 3, 7)))
        mutate("MULTI: perm 7, contract 10 on 20 Feb, error 18%, endorse TAT 3",
               {"B8": 7, "F5": 10, "F6": "2027-02-20", "B12": 0.18, "B16": 3},
               lambda c: [setattr(c, k, v) for k, v in (("permanent_associates", 7), ("contract_count", 10),
                                                         ("contract_decision_date", D(2027, 2, 20)),
                                                         ("initial_error_rate", 0.18), ("endorsement_tat", 3))])
        # Add a 26th client in empty slot row 51
        mutate("Add new client Z (2,000 lives, 24 Mar, Insurer 4)",
               {"A51": 26, "B51": "Z", "C51": "Client Z", "D51": 2000, "E51": "2027-03-24", "F51": "Insurer 4", "J51": "No"},
               lambda c: c.clients.append(type(c.clients[0])(26, "Z", "Client Z", 2000, D(2027, 3, 24), "Insurer 4")))
        # Restore check
        check("Restored defaults", plan_cfg(base))

        # Invalid input check: negative lives must trigger FAIL banner
        inp.Range("D26").Value = -5
        excel.CalculateFull()
        res["invalid_input_banner"] = au.Range("B3").Value
        inp.Range("D26").Value = 950
        excel.CalculateFull()
        res["final_status"] = au.Range("B3").Value
        res["formula_error_scan_daily"] = int(excel.Evaluate("SUMPRODUCT(--ISERROR(DAILY_ENGINE!A4:EY49))"))
        wb.Save()
        wb.Close(SaveChanges=False)
    finally:
        excel.Quit()
    res["all_pass"] = all(t["result"] == "PASS" for t in res["tests"]) and all(s["match"] for s in res["scenarios"]) \
        and "FAIL" in str(res["invalid_input_banner"]) and res["formula_error_scan_daily"] == 0
    out = ROOT / "09_Test_Results" / "EXCEL_VERIFICATION_RESULTS.json"
    out.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print("ALL PASS:", res["all_pass"], "| invalid banner:", res["invalid_input_banner"])


if __name__ == "__main__":
    main()
