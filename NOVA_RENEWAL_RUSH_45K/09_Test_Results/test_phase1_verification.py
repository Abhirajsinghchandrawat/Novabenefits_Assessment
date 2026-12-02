"""
Phase 1 Automated Source-Data, Calendar, Parameter & Architecture Verification Suite.
Validates extracted source data against PDF ground truth, 2027 calendar arithmetic,
operational constraints, folder structure, and zero-drift integer rounding identities.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import string
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_ROOT / "01_Source_Data"
ASSUMPTIONS_DIR = PROJECT_ROOT / "08_Assumptions"
TEST_DIR = PROJECT_ROOT / "09_Test_Results"

# Independent Ground Truth from Founder_s_Office_Assignment.pdf (Pages 2-3)
PDF_GROUND_TRUTH = [
    ("D", 950, "Mon 15 Feb", "Insurer 3"),
    ("E", 650, "Tue 16 Feb", "Insurer 1"),
    ("F", 900, "Wed 17 Feb", "Insurer 1"),
    ("G", 1150, "Thu 18 Feb", "Insurer 1"),
    ("H", 800, "Fri 19 Feb", "Insurer 2"),
    ("I", 1000, "Mon 22 Feb", "Insurer 4"),
    ("J", 800, "Tue 23 Feb", "Insurer 4"),
    ("K", 1000, "Wed 24 Feb", "Insurer 3"),
    ("L", 850, "Thu 25 Feb", "Insurer 4"),
    ("M", 700, "Fri 26 Feb", "Insurer 4"),
    ("N", 600, "Sat 27 Feb", "Insurer 3"),
    ("O", 500, "Mon 1 Mar", "Insurer 3"),
    ("P", 750, "Tue 2 Mar", "Insurer 2"),
    ("Q", 400, "Wed 3 Mar", "Insurer 2"),
    ("R", 1100, "Thu 4 Mar", "Insurer 2"),
    ("S", 1050, "Fri 5 Mar", "Insurer 1"),
    ("T", 900, "Sat 6 Mar", "Insurer 3"),
    ("U", 450, "Tue 9 Mar", "Insurer 4"),
    ("V", 1100, "Wed 10 Mar", "Insurer 3"),
    ("W", 700, "Thu 11 Mar", "Insurer 4"),
    ("X", 550, "Fri 12 Mar", "Insurer 3"),
    ("Y", 1100, "Sat 13 Mar", "Insurer 1"),
    ("A", 12000, "Thu 18 Mar", "Insurer 2"),
    ("B", 9000, "Sat 20 Mar", "Insurer 1"),
    ("C", 6000, "Mon 22 Mar", "Insurer 2"),
]


def load_clients() -> list[dict]:
    path = SOURCE_DIR / "clients_schedule.csv"
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_parameters() -> dict:
    path = SOURCE_DIR / "operating_parameters.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def test_canonical_folder_structure_exists():
    expected_subdirs = [
        "01_Source_Data",
        "02_Calculation_Engine",
        "03_Excel_Capacity_Model",
        "04_Scenario_Analysis",
        "05_Employee_Verification_App",
        "06_Command_Centre_Tracker",
        "07_Executive_Documentation",
        "08_Assumptions",
        "09_Test_Results",
        "10_Submission_Package",
    ]
    for subdir in expected_subdirs:
        p = PROJECT_ROOT / subdir
        assert p.exists() and p.is_dir(), f"Missing required directory: {subdir}"

    required_phase1_files = [
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "PROGRESS_TRACKER.md",
        SOURCE_DIR / "clients_schedule.csv",
        SOURCE_DIR / "operating_parameters.json",
        SOURCE_DIR / "REQUIREMENTS_CHECKLIST_AND_RTM.md",
        SOURCE_DIR / "TECHNICAL_ARCHITECTURE.md",
        ASSUMPTIONS_DIR / "ASSUMPTIONS_REGISTER.md",
    ]
    for fp in required_phase1_files:
        assert fp.exists() and fp.stat().st_size > 100, f"Missing or empty Phase 1 file: {fp}"


def test_client_schedule_count_uniqueness_and_totals():
    rows = load_clients()
    assert len(rows) == 25, f"Expected exactly 25 clients, got {len(rows)}"

    client_ids = [r["client_id"] for r in rows]
    assert len(set(client_ids)) == 25, "Duplicate client_ids detected"
    assert set(client_ids) == set(string.ascii_uppercase[:25]), "Client IDs must be A..Y"

    lives = [int(r["lives"]) for r in rows]
    assert all(x > 0 for x in lives), "All client lives must be positive integers"
    assert sum(lives) == 45_000, f"Expected total lives = 45,000, got {sum(lives)}"

    abc_lives = sum(int(r["lives"]) for r in rows if r["client_id"] in {"A", "B", "C"})
    dy_lives = sum(int(r["lives"]) for r in rows if r["client_id"] not in {"A", "B", "C"})
    assert abc_lives == 27_000
    assert dy_lives == 18_000


def test_client_schedule_matches_pdf_ground_truth_and_2027_calendar():
    rows = load_clients()
    parsed_dates = []
    for idx, (row, truth) in enumerate(zip(rows, PDF_GROUND_TRUTH), start=1):
        exp_id, exp_lives, exp_label, exp_insurer = truth
        assert int(row["arrival_order"]) == idx
        assert row["client_id"] == exp_id
        assert row["client_name"] == f"Client {exp_id}"
        assert int(row["lives"]) == exp_lives
        assert row["pdf_day_label"] == exp_label
        assert row["insurer"] == exp_insurer

        d = dt.date.fromisoformat(row["arrival_date"])
        assert d.year == 2027
        computed_label = f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"
        assert computed_label == exp_label, (
            f"2027 calendar mismatch for Client {exp_id}: {d} is '{computed_label}', PDF states '{exp_label}'"
        )
        assert d.weekday() != 6, f"Client {exp_id} unexpectedly arrives on a Sunday"
        parsed_dates.append(d)

    assert parsed_dates == sorted(parsed_dates), "Client schedule must be in chronological arrival order"


def test_insurer_distribution_reconciles_to_45000():
    rows = load_clients()
    by_insurer: dict[str, int] = {}
    for r in rows:
        by_insurer[r["insurer"]] = by_insurer.get(r["insurer"], 0) + int(r["lives"])

    assert by_insurer == {
        "Insurer 1": 13_850,
        "Insurer 2": 21_050,
        "Insurer 3": 5_600,
        "Insurer 4": 4_500,
    }
    assert sum(by_insurer.values()) == 45_000


def test_operating_parameters_and_2027_critical_dates():
    params = load_parameters()

    start = dt.date.fromisoformat(params["timeline"]["simulation_start_date"])
    policy_start = dt.date.fromisoformat(params["timeline"]["policy_start_date"])
    billing_end = dt.date.fromisoformat(params["timeline"]["contract_billing_end_date"])

    assert start == dt.date(2027, 2, 15) and start.strftime("%A") == "Monday"
    assert policy_start == dt.date(2027, 4, 1) and policy_start.strftime("%A") == "Thursday"
    assert billing_end == dt.date(2027, 3, 31) and billing_end.strftime("%A") == "Wednesday"

    total_days = (policy_start - start).days + 1
    assert total_days == 46
    assert params["timeline"]["total_simulation_calendar_days"] == 46

    all_days = [start + dt.timedelta(days=i) for i in range(total_days)]
    sundays = [d for d in all_days if d.weekday() == 6]
    working_days = [d for d in all_days if d.weekday() < 6]
    assert len(sundays) == 6
    assert len(working_days) == 40

    # Baseline capacity check
    perm = params["permanent_operations"]
    assert perm["permanent_associates"] * perm["productivity_per_associate_per_working_day"] == 1800
    assert perm["initial_daily_capacity"] == 1800

    # Error rate split check
    dq = params["data_quality_and_rework"]
    e0, d0 = dq["initial_error_rate"], dq["error_detection_rate"]
    assert math.isclose(1.0 - e0, 0.85)
    assert math.isclose(e0 * d0, 0.12)
    assert math.isclose(e0 * (1.0 - d0), 0.03)

    # Last safe upload date arithmetic (27 Mar -> 31 Mar endorse -> 1 Apr e-card)
    endorse_tat = params["insurer_processing"]["upload_to_endorsement_tat_calendar_days"]
    ecard_tat = params["insurer_processing"]["endorsement_to_ecard_tat_calendar_days"]
    last_safe_upload = policy_start - dt.timedelta(days=endorse_tat + ecard_tat)
    assert last_safe_upload == dt.date(2027, 3, 27)
    assert last_safe_upload.strftime("%A") == "Saturday"
    assert (dt.date(2027, 3, 28) + dt.timedelta(days=endorse_tat + ecard_tat)) == dt.date(2027, 4, 2)


def test_hr_template_eligibility_and_automation_go_live_math():
    rows = load_clients()
    params = load_parameters()
    start = dt.date.fromisoformat(params["timeline"]["simulation_start_date"])
    lead = params["levers"]["hr_validation_template"]["min_lead_time_calendar_days_before_arrival"]

    ineligible = [
        r["client_id"]
        for r in rows
        if (dt.date.fromisoformat(r["arrival_date"]) - start).days < lead
    ]
    eligible = [
        r["client_id"]
        for r in rows
        if (dt.date.fromisoformat(r["arrival_date"]) - start).days >= lead
    ]
    assert ineligible == ["D", "E", "F", "G", "H"]
    assert len(eligible) == 20
    assert eligible[0] == "I"  # Mon 22 Feb 2027 (22 Feb - 15 Feb == 7 days)

    # Automation earliest build start = Mon 1 Mar 2027, 10 Mon-Sat working days -> live Fri 12 Mar 2027
    auto = params["levers"]["bulk_validation_automation"]
    build_start = dt.date.fromisoformat(auto["earliest_build_start_date"])
    assert build_start == dt.date(2027, 3, 1) and build_start.strftime("%A") == "Monday"

    work_days_elapsed = 0
    cursor = build_start
    while work_days_elapsed < auto["build_duration_working_days"]:
        if cursor.weekday() < 6:
            work_days_elapsed += 1
        if work_days_elapsed < auto["build_duration_working_days"]:
            cursor += dt.timedelta(days=1)

    tenth_build_day = cursor
    assert tenth_build_day == dt.date(2027, 3, 11) and tenth_build_day.strftime("%A") == "Thursday"

    go_live_day = tenth_build_day + dt.timedelta(days=1)
    while go_live_day.weekday() == 6:
        go_live_day += dt.timedelta(days=1)
    assert go_live_day == dt.date(2027, 3, 12) and go_live_day.strftime("%A") == "Friday"


@pytest.mark.parametrize("error_rate", [0.0, 0.06, 0.15, 0.20, 1.0])
@pytest.mark.parametrize("detection_rate", [0.0, 0.80, 0.90, 1.0])
def test_two_stage_quotient_rounding_zero_drift_and_monotonicity(
    error_rate: float, detection_rate: float
):
    """
    Proves that the Two-Stage QUOTIENT integer allocation rule produces:
    1. Non-negative daily increments (clean, caught, missed >= 0) for any arbitrary slice step.
    2. Exact daily reconciliation (clean + caught + missed == slice_size).
    3. Exact full-batch conservation across all 25 client sizes.
    """
    rows = load_clients()
    total_clean_portfolio = 0
    total_caught_portfolio = 0
    total_missed_portfolio = 0

    for r in rows:
        n = int(r["lives"])
        # Match Excel ROUND half-away-from-zero for positive numbers: int(math.floor(x + 0.5))
        total_err = int(math.floor(n * error_rate + 0.5))
        caught_total = int(math.floor(total_err * detection_rate + 0.5))
        missed_total = total_err - caught_total
        clean_total = n - total_err
        assert clean_total + caught_total + missed_total == n

        # Simulate arbitrary uneven multi-day validation slices (e.g., steps of 137 records)
        u_prev = 0
        e_prev = 0
        k_prev = 0
        sum_clean = sum_caught = sum_missed = 0

        while u_prev < n:
            u_curr = min(n, u_prev + 137)
            e_curr = (2 * total_err * u_curr + n) // (2 * n)
            k_curr = (2 * caught_total * e_curr + total_err) // (2 * total_err) if total_err > 0 else 0

            du = u_curr - u_prev
            de = e_curr - e_prev
            dk = k_curr - k_prev
            dm = de - dk
            dc = du - de

            assert dc >= 0 and dk >= 0 and dm >= 0, (
                f"Negative slice increment at u={u_prev}->{u_curr} for N={n}: dc={dc}, dk={dk}, dm={dm}"
            )
            assert dc + dk + dm == du

            sum_clean += dc
            sum_caught += dk
            sum_missed += dm

            u_prev, e_prev, k_prev = u_curr, e_curr, k_curr

        assert sum_clean == clean_total
        assert sum_caught == caught_total
        assert sum_missed == missed_total

        total_clean_portfolio += sum_clean
        total_caught_portfolio += sum_caught
        total_missed_portfolio += sum_missed

    assert total_clean_portfolio + total_caught_portfolio + total_missed_portfolio == 45_000
