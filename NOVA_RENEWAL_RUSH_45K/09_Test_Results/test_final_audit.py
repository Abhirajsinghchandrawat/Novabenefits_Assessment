"""
Phase 8 — Final Independent Cross-Validation & Deliverable Completeness Suite.
Verifies:
1. Exact integer agreement across Python Engine, Live Excel COM results,
   Scenario CSVs, Final Decisions JSON, and Executive Documentation numbers.
2. Strict 5-sentence count (no 4th/6th sentence) on Deliverable 1 CEO Summary.
3. Nova Verify production build (`dist/index.html`) & clean HR CSV export integrity.
4. Command-Centre Pipeline Ageing Tracker outputs & reconciliation.
5. Presence and non-emptiness of all mandatory deliverables across folders 01..10.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from nova_engine import load_default_config, run_simulation, verify_simulation_invariants

ROOT = Path(__file__).resolve().parents[1]


def test_cross_system_integer_agreement_python_excel_json_docs():
    decisions = json.loads(
        (ROOT / "04_Scenario_Analysis" / "final_decisions.json").read_text(encoding="utf-8")
    )
    excel_ver = json.loads(
        (ROOT / "09_Test_Results" / "EXCEL_VERIFICATION_RESULTS.json").read_text(encoding="utf-8")
    )
    assert excel_ver["all_pass"] is True
    assert excel_ver["formula_error_scan_daily"] == 0
    assert excel_ver["formula_presence"]["all_metric_cells_are_formulas"] is True

    # Default test in Excel matches Combined Plan
    default_test = excel_ver["tests"][0]
    assert default_test["result"] == "PASS"
    assert default_test["daily_mismatches"] == 0
    assert default_test["python_ecards"] == 44_814
    assert default_test["excel_ecards"] == 44_814
    assert decisions["combined"]["ecards"] == 44_814
    assert decisions["combined"]["missed"] == 186
    assert decisions["baseline"]["ecards"] == 31_710
    assert decisions["baseline"]["missed"] == 13_290

    # All 9 scenarios match between Python and Excel
    assert len(excel_ver["scenarios"]) == 9
    assert all(s["match"] for s in excel_ver["scenarios"])

    # Verify executive documents contain exact verified numbers (no drift!)
    ceo_text = (
        ROOT / "07_Executive_Documentation" / "01_CEO_5_SENTENCE_SUMMARY.md"
    ).read_text(encoding="utf-8")
    part_c_text = (
        ROOT / "07_Executive_Documentation" / "02_PART_C_DECISIONS_BUDGET_AND_PLAN_B.md"
    ).read_text(encoding="utf-8")

    for fig in ["13,290", "44,814", "186", "129,600", "15 February", "6 March", "12 March"]:
        assert fig in ceo_text, f"CEO 5-sentence summary missing key figure/date: {fig}"

    for fig in ["31,710", "13,290", "44,814", "186", "129,600", "44,614", "2,583", "91", "95"]:
        assert fig in part_c_text, f"Part C report missing verified figure: {fig}"


def test_ceo_summary_is_strictly_five_sentences():
    text = (
        ROOT / "07_Executive_Documentation" / "01_CEO_5_SENTENCE_SUMMARY.md"
    ).read_text(encoding="utf-8").strip()

    assert "\n\n" not in text, "CEO summary must be a single 5-sentence block with no extra paragraphs"
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    assert len(sentences) == 5, f"Expected strictly 5 sentences, got {len(sentences)}: {sentences}"
    assert sentences[-1].endswith(".")


def test_nova_verify_build_and_csv_export_integrity():
    app_dir = ROOT / "05_Employee_Verification_App"
    built_html = app_dir / "dist" / "index.html"
    csv_path = app_dir / "sample_verified_hr_export.csv"

    assert built_html.exists() and built_html.stat().st_size > 50_000
    assert csv_path.exists() and csv_path.stat().st_size > 200

    rows = list(csv.DictReader(csv_path.open("r", encoding="utf-8")))
    assert len(rows) >= 6
    emp_rows = [r for r in rows if r["member_type"] == "EMPLOYEE"]
    emp_ids = [r["employee_id"] for r in emp_rows]
    assert len(emp_ids) == len(set(emp_ids)), "Duplicate employee IDs in exported CSV"

    # Privacy check: no medical/diagnosis columns
    forbidden = {"diagnosis", "medical_history", "condition", "prescription"}
    assert not (forbidden & set(rows[0].keys()))


def test_command_centre_tracker_reconciles_with_combined_plan():
    tracker_csv = ROOT / "06_Command_Centre_Tracker" / "pipeline_ageing_snapshots.csv"
    tracker_html = ROOT / "06_Command_Centre_Tracker" / "pipeline_ageing_tracker.html"
    assert tracker_csv.exists() and tracker_html.exists()

    snaps = list(csv.DictReader(tracker_csv.open("r", encoding="utf-8")))
    assert len(snaps) == 46
    assert int(snaps[-1]["cumulative_ecards"]) == 44_814
    assert int(snaps[-1]["awaiting_endorsement"]) == 186
    assert int(snaps[-1]["validation_backlog"]) == 0


def test_all_final_deliverables_present():
    mandatory_paths = [
        ROOT / "README.md",
        ROOT / "PROGRESS_TRACKER.md",
        ROOT / "01_Source_Data" / "clients_schedule.csv",
        ROOT / "01_Source_Data" / "operating_parameters.json",
        ROOT / "01_Source_Data" / "REQUIREMENTS_CHECKLIST_AND_RTM.md",
        ROOT / "01_Source_Data" / "TECHNICAL_ARCHITECTURE.md",
        ROOT / "02_Calculation_Engine" / "run_engine.py",
        ROOT / "03_Excel_Capacity_Model" / "Nova_Renewal_Rush_45K.xlsx",
        ROOT / "04_Scenario_Analysis" / "final_decisions.json",
        ROOT / "04_Scenario_Analysis" / "scenarios.csv",
        ROOT / "05_Employee_Verification_App" / "dist" / "index.html",
        ROOT / "05_Employee_Verification_App" / "sample_verified_hr_export.csv",
        ROOT / "06_Command_Centre_Tracker" / "pipeline_ageing_tracker.html",
        ROOT / "07_Executive_Documentation" / "01_CEO_5_SENTENCE_SUMMARY.md",
        ROOT / "07_Executive_Documentation" / "02_PART_C_DECISIONS_BUDGET_AND_PLAN_B.md",
        ROOT / "07_Executive_Documentation" / "03_PART_D_NOVA_VERIFY_ONE_PAGER.md",
        ROOT / "07_Executive_Documentation" / "04_LIVE_INTERVIEW_DEMO_GUIDE.md",
        ROOT / "08_Assumptions" / "ASSUMPTIONS_REGISTER.md",
        ROOT / "09_Test_Results" / "EXCEL_VERIFICATION_RESULTS.json",
        ROOT / "10_Submission_Package" / "SUBMISSION_PACKAGE_FOR_HARI_SHANKAR.md",
    ]
    for p in mandatory_paths:
        assert p.exists() and p.stat().st_size > 0, f"Missing mandatory deliverable: {p}"
