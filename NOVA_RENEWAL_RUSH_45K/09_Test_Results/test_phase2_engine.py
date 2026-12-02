"""
Phase 2 Comprehensive Automated Verification Suite for `nova_engine`.
Covers:
- Baseline first-principles verification & all 20 daily metrics
- Error lifecycle isolation (Cohort 1 Clean, Cohort 2 Caught, Cohort 3 Missed)
- FIFO queue ordering, carryover, rework priority & client identity preservation
- All 2027 date/calendar boundaries (Saturday arrivals, Sunday rules, 27 vs 28 Mar upload,
  Sunday contractor start, automation 10-working-day build)
- Critical dates verification against literal 1-record simulation probes
- All 11 mandatory input sensitivity cases (Section 14D) + multi-input combinations
- All 14 mandatory edge cases & invalid-input error handling (Section 14E)
"""

from __future__ import annotations

import datetime as dt

import pytest

from nova_engine import (
    ClientScheduleRow,
    ContractTranche,
    compute_automation_schedule,
    compute_contractor_schedule,
    compute_critical_dates,
    compute_plan_b_segmentation,
    load_default_config,
    run_simulation,
    validate_config,
    verify_simulation_invariants,
)


def assert_all_invariants(sim):
    inv = verify_simulation_invariants(sim)
    failed = [k for k, v in inv.items() if not v]
    assert not failed, f"Simulation invariants failed: {failed}"


# ---------------------------------------------------------------------------
# 1. Baseline & First-Principles Verification
# ---------------------------------------------------------------------------


def test_baseline_simulation_first_principles_and_20_daily_metrics():
    cfg = load_default_config()
    sim = run_simulation(cfg, strict_baseline_portfolio=True)
    assert_all_invariants(sim)

    assert len(sim.daily_rows) == 46
    assert sim.daily_rows[0].date == dt.date(2027, 2, 15)
    assert sim.daily_rows[-1].date == dt.date(2027, 4, 1)

    # First-principles verified baseline figures:
    # Clients D..Y = 18,000; Client A clean = 10,200; Client B clean (out of 4,129 validated by 27 Mar) = 3,510; Client C = 0
    assert sim.total_portfolio_lives == 45_000
    assert sim.ecards_on_policy_start == 31_710
    assert sim.missed_lives_on_policy_start == 13_290
    assert sim.total_contract_cost_inr == 0

    by_cid = {c.client_id: c for c in sim.client_outcomes}
    for cid, c in by_cid.items():
        if cid not in {"A", "B", "C"}:
            assert c.ecards_by_deadline == c.lives, f"Expected Client {cid} 100% e-carded"
            assert c.missed_deadline_lives == 0

    assert by_cid["A"].ecards_by_deadline == 10_200
    assert by_cid["A"].missed_deadline_lives == 1_800
    assert by_cid["B"].ecards_by_deadline == 3_510
    assert by_cid["B"].missed_deadline_lives == 5_490
    assert by_cid["C"].ecards_by_deadline == 0
    assert by_cid["C"].missed_deadline_lives == 6_000

    # Verify all 20 required daily columns exist in DataFrame export
    df = sim.to_daily_dataframe()
    required_20_cols = [
        "new_records_arriving",
        "corrected_records_returning",
        "total_available_records",
        "opening_backlog",
        "permanent_capacity",
        "contract_capacity",
        "total_validation_capacity",
        "records_validated",
        "closing_backlog",
        "caught_errors",
        "clean_records_uploaded",
        "missed_errors_uploaded",
        "total_insurer_uploads",
        "insurer_endorsements",
        "insurer_rejections",
        "records_awaiting_endorsement",
        "records_awaiting_ecard",
        "successful_ecards_generated",
        "cumulative_successful_ecards",
        "remaining_unresolved_lives",
    ]
    for col in required_20_cols:
        assert col in df.columns, f"Missing required daily metric column: {col}"

    # Verify Plan B segmentation reconciles to 13,290
    pb = compute_plan_b_segmentation(sim)
    assert pb.total_missed_lives == 13_290
    assert (
        pb.awaiting_validation
        + pb.awaiting_hr_correction
        + pb.awaiting_insurer_endorsement
        + pb.awaiting_ecard_generation
        + pb.insurer_rejected_in_hr_loop
        + pb.not_yet_arrived
        == 13_290
    )


# ---------------------------------------------------------------------------
# 2. Isolated Error Lifecycle Tests (Cohorts 1, 2, and 3)
# ---------------------------------------------------------------------------


def test_cohort_1_clean_only_lifecycle():
    cfg = load_default_config()
    cfg.initial_error_rate = 0.0
    cfg.clients = [
        ClientScheduleRow(1, "T1", "Test Clean", 1000, dt.date(2027, 2, 15), "Insurer 1")
    ]
    sim = run_simulation(cfg)
    assert_all_invariants(sim)
    by_dt = {r.date: r for r in sim.daily_rows}

    assert by_dt[dt.date(2027, 2, 15)].clean_records_uploaded == 1000
    assert by_dt[dt.date(2027, 2, 15)].caught_errors == 0
    assert by_dt[dt.date(2027, 2, 19)].insurer_endorsements == 1000  # +4d
    assert by_dt[dt.date(2027, 2, 20)].successful_ecards_generated == 1000  # +5d
    assert sim.ecards_on_policy_start == 1000


def test_cohort_2_caught_errors_lifecycle_no_double_counting():
    cfg = load_default_config()
    cfg.initial_error_rate = 1.0
    cfg.error_detection_rate = 1.0
    cfg.clients = [
        ClientScheduleRow(1, "T2", "Test Caught", 500, dt.date(2027, 2, 15), "Insurer 2")
    ]
    sim = run_simulation(cfg)
    assert_all_invariants(sim)
    by_dt = {r.date: r for r in sim.daily_rows}

    # Day 0 (Mon 15 Feb): 500 validated, all 500 caught, 0 uploaded
    assert by_dt[dt.date(2027, 2, 15)].records_validated == 500
    assert by_dt[dt.date(2027, 2, 15)].caught_errors == 500
    assert by_dt[dt.date(2027, 2, 15)].total_insurer_uploads == 0

    # Day +3 (Thu 18 Feb): 500 return from HR, revalidated cleanly, uploaded same day
    assert by_dt[dt.date(2027, 2, 18)].corrected_records_returning == 500
    assert by_dt[dt.date(2027, 2, 18)].clean_records_uploaded == 500

    # Endorsed +4d on Mon 22 Feb (across Sunday!), e-carded +1d on Tue 23 Feb
    assert by_dt[dt.date(2027, 2, 22)].insurer_endorsements == 500
    assert by_dt[dt.date(2027, 2, 23)].successful_ecards_generated == 500
    assert sim.ecards_on_policy_start == 500


def test_cohort_3_missed_errors_rejected_not_endorsed_then_reworked():
    cfg = load_default_config()
    cfg.initial_error_rate = 1.0
    cfg.error_detection_rate = 0.0
    cfg.clients = [
        ClientScheduleRow(1, "T3", "Test Missed", 400, dt.date(2027, 2, 15), "Insurer 3")
    ]
    sim = run_simulation(cfg)
    assert_all_invariants(sim)
    by_dt = {r.date: r for r in sim.daily_rows}

    # Mon 15 Feb: 400 missed errors uploaded (NOT clean!)
    assert by_dt[dt.date(2027, 2, 15)].missed_errors_uploaded == 400
    assert by_dt[dt.date(2027, 2, 15)].clean_records_uploaded == 0
    assert by_dt[dt.date(2027, 2, 15)].total_insurer_uploads == 400

    # Fri 19 Feb (+4d): 0 endorsed, 400 rejected!
    assert by_dt[dt.date(2027, 2, 19)].insurer_endorsements == 0
    assert by_dt[dt.date(2027, 2, 19)].insurer_rejections == 400
    assert by_dt[dt.date(2027, 2, 20)].successful_ecards_generated == 0

    # Mon 22 Feb (+3d after rejection): 400 return from HR, revalidated & uploaded cleanly
    assert by_dt[dt.date(2027, 2, 22)].corrected_records_returning == 400
    assert by_dt[dt.date(2027, 2, 22)].clean_records_uploaded == 400

    # Fri 26 Feb (+4d): 400 endorsed; Sat 27 Feb (+1d): 400 e-carded
    assert by_dt[dt.date(2027, 2, 26)].insurer_endorsements == 400
    assert by_dt[dt.date(2027, 2, 27)].successful_ecards_generated == 400
    assert sim.ecards_on_policy_start == 400


# ---------------------------------------------------------------------------
# 3. Calendar, Weekend, Deadline Boundary, Hiring & Automation Date Tests (Section 14C)
# ---------------------------------------------------------------------------


def test_fifo_same_day_multiple_clients_with_different_error_rates_and_carryover():
    cfg = load_default_config()
    # Two clients arrive on the same date (Mon 22 Feb):
    # First client has HR template (6% error), second has standard 15% error.
    # Daily capacity = 1,800; combined = 3,600 -> Day 1 validates 100% of C1, Day 2 validates 100% of C2!
    cfg.clients = [
        ClientScheduleRow(
            1,
            "C_TMPL",
            "Template Client",
            1800,
            dt.date(2027, 2, 22),
            "Insurer 1",
            hr_template_selected=True,
            hr_template_dispatch_date=dt.date(2027, 2, 15),
        ),
        ClientScheduleRow(
            2,
            "C_STD",
            "Standard Client",
            1800,
            dt.date(2027, 2, 22),
            "Insurer 2",
            hr_template_selected=False,
        ),
    ]
    sim = run_simulation(cfg)
    assert_all_invariants(sim)
    by_dt = {r.date: r for r in sim.daily_rows}

    # Mon 22 Feb validates C_TMPL (1,800 * 6% = 108 errors: 86 caught, 22 missed, 1,692 clean)
    assert by_dt[dt.date(2027, 2, 22)].records_validated == 1800
    assert by_dt[dt.date(2027, 2, 22)].caught_errors == 86
    assert by_dt[dt.date(2027, 2, 22)].missed_errors_uploaded == 22
    assert by_dt[dt.date(2027, 2, 22)].clean_records_uploaded == 1692
    assert by_dt[dt.date(2027, 2, 22)].closing_backlog == 1800

    # Tue 23 Feb validates C_STD (1,800 * 15% = 270 errors: 216 caught, 54 missed, 1,530 clean)
    assert by_dt[dt.date(2027, 2, 23)].opening_backlog == 1800
    assert by_dt[dt.date(2027, 2, 23)].records_validated == 1800
    assert by_dt[dt.date(2027, 2, 23)].caught_errors == 216
    assert by_dt[dt.date(2027, 2, 23)].missed_errors_uploaded == 54
    assert by_dt[dt.date(2027, 2, 23)].clean_records_uploaded == 1530
    assert by_dt[dt.date(2027, 2, 23)].closing_backlog == 0


def test_sunday_insurer_and_correction_exact_counts():
    cfg = load_default_config()
    cfg.initial_error_rate = 0.20
    cfg.error_detection_rate = 0.50  # 1000 lives -> 800 clean, 100 caught, 100 missed
    cfg.clients = [
        ClientScheduleRow(1, "C_TUE", "Tue Client", 1000, dt.date(2027, 2, 16), "Insurer 1"),
        ClientScheduleRow(2, "C_WED", "Wed Client", 1000, dt.date(2027, 2, 17), "Insurer 1"),
        ClientScheduleRow(3, "C_THU", "Thu Client", 1000, dt.date(2027, 2, 18), "Insurer 2"),
    ]
    sim = run_simulation(cfg)
    assert_all_invariants(sim)
    by_dt = {r.date: r for r in sim.daily_rows}

    sun = by_dt[dt.date(2027, 2, 21)]
    # Tue 16 Feb clean (800) -> endorsed Sat 20 Feb -> e-card generated on SUN 21 FEB!
    assert sun.successful_ecards_generated == 800
    # Wed 17 Feb clean (800) & missed (100) -> 800 endorsed & 100 rejected on SUN 21 FEB!
    assert sun.insurer_endorsements == 800
    assert sun.insurer_rejections == 100
    # Thu 18 Feb caught (100) -> returns from HR on SUN 21 FEB, cannot be validated until Mon 22 Feb!
    assert sun.corrected_records_returning == 100
    assert sun.records_validated == 0
    assert sun.closing_backlog == 100
    assert by_dt[dt.date(2027, 2, 22)].opening_backlog == 100
    assert by_dt[dt.date(2027, 2, 22)].records_validated == 100


def test_upload_boundary_27_march_vs_28_march():
    # Sat 27 Mar clean upload -> 1 Apr e-card (makes deadline)
    cfg_27 = load_default_config()
    cfg_27.initial_error_rate = 0.0
    cfg_27.clients = [
        ClientScheduleRow(1, "U27", "Sat 27 Mar", 500, dt.date(2027, 3, 27), "Insurer 1")
    ]
    sim_27 = run_simulation(cfg_27)
    assert_all_invariants(sim_27)
    assert sim_27.ecards_on_policy_start == 500
    assert sim_27.missed_lives_on_policy_start == 0

    # Sun 28 Mar clean upload (even with Sunday processing enabled!) -> 2 Apr e-card (misses 1 Apr!)
    cfg_28 = load_default_config()
    cfg_28.initial_error_rate = 0.0
    cfg_28.sunday_processing = True
    cfg_28.clients = [
        ClientScheduleRow(1, "U28", "Sun 28 Mar", 500, dt.date(2027, 3, 28), "Insurer 1")
    ]
    sim_28 = run_simulation(cfg_28)
    assert_all_invariants(sim_28)
    assert sim_28.ecards_on_policy_start == 0
    assert sim_28.missed_lives_on_policy_start == 500


def test_contractor_sunday_start_ramp_up_and_billing_through_31_march():
    cfg = load_default_config()
    # Decision Tue 16 Feb + 5d = Sun 21 Feb -> Productive Working Day 1 must be Mon 22 Feb!
    cfg.contract_count = 4
    cfg.contract_decision_date = dt.date(2027, 2, 16)
    dates = [cfg.start_date + dt.timedelta(days=i) for i in range(46)]
    auto = compute_automation_schedule(cfg, dates)
    cont = compute_contractor_schedule(cfg, dates, auto)

    tr = cont.tranche_details[0]
    assert tr.eligible_calendar_date == dt.date(2027, 2, 21)  # Sunday
    assert tr.first_productive_working_date == dt.date(2027, 2, 22)  # Monday
    assert tr.last_ramp_working_date == dt.date(2027, 2, 27)  # 6th working day (Mon-Sat)
    assert tr.first_full_productivity_date == dt.date(2027, 3, 1)  # Mon 1 Mar

    # Sunday 21 Feb: 0 capacity, 0 cost
    assert cont.daily_capacity[dt.date(2027, 2, 21)] == 0
    assert cont.daily_cost_inr[dt.date(2027, 2, 21)] == 0

    # Ramp days (22-27 Feb): 4 * 300 * 50% = 600/day
    for d_day in range(22, 28):
        d = dt.date(2027, 2, d_day)
        assert cont.daily_capacity[d] == 600
        assert cont.daily_cost_inr[d] == 4 * 1800

    # Full day Mon 1 Mar: 4 * 300 * 100% = 1,200/day
    assert cont.daily_capacity[dt.date(2027, 3, 1)] == 1200

    # Working days from Mon 22 Feb through Wed 31 Mar:
    # 22-27 Feb (6) + Mar 1-31 has 31 days minus 4 Sundays (7, 14, 21, 28 Mar) = 27 -> 6 + 27 = 33 working days!
    assert tr.billed_working_days == 33
    assert cont.total_cost_inr == 4 * 33 * 1800
    # 1 April: 0 contract cost
    assert cont.daily_cost_inr[dt.date(2027, 4, 1)] == 0


def test_automation_request_before_on_and_after_1_march():
    cfg = load_default_config()
    dates = [cfg.start_date + dt.timedelta(days=i) for i in range(46)]

    # Requested 15 Feb -> Build starts Mon 1 Mar, 10th workday Thu 11 Mar, live Fri 12 Mar
    cfg.automation_enabled = True
    cfg.automation_request_date = dt.date(2027, 2, 15)
    s1 = compute_automation_schedule(cfg, dates)
    assert s1.build_start_date == dt.date(2027, 3, 1)
    assert s1.last_build_working_day == dt.date(2027, 3, 11)
    assert s1.first_live_working_day == dt.date(2027, 3, 12)
    assert s1.daily_full_productivity[dt.date(2027, 3, 11)] == 300
    assert s1.daily_full_productivity[dt.date(2027, 3, 12)] == 450

    # Requested Sun 7 Mar -> Build starts Mon 8 Mar, 10th workday Thu 18 Mar, live Fri 19 Mar
    cfg.automation_request_date = dt.date(2027, 3, 7)
    s2 = compute_automation_schedule(cfg, dates)
    assert s2.build_start_date == dt.date(2027, 3, 8)
    assert s2.last_build_working_day == dt.date(2027, 3, 18)
    assert s2.first_live_working_day == dt.date(2027, 3, 19)


# ---------------------------------------------------------------------------
# 4. Critical Dates Cross-Verification Against Literal Probe Runs
# ---------------------------------------------------------------------------


def test_critical_dates_verified_by_literal_simulation_injection():
    cfg = load_default_config()
    base_sim = run_simulation(cfg)
    crit = compute_critical_dates(base_sim)

    assert crit.effective_working_last_upload_date == dt.date(2027, 3, 27)
    assert crit.clean_record_arrival.theoretical_zero_queue_last_safe_date == dt.date(2027, 3, 27)
    assert crit.caught_error_arrival.theoretical_zero_queue_last_safe_date == dt.date(2027, 3, 24)
    assert crit.missed_error_arrival.theoretical_zero_queue_last_safe_date == dt.date(2027, 3, 20)

    # Verify clean arrival cutoff: injecting a 1-life clean client (0% template error via custom config)
    # After 19 Mar arrivals -> makes 1 Apr; after 20 Mar arrivals (behind Client B's 9,000) -> misses 1 Apr!
    for probe_date, expected_saved in [
        (dt.date(2027, 3, 19), 1),
        (dt.date(2027, 3, 20), 0),
    ]:
        c_probe = cfg.clone()
        c_probe.hr_template_error_rate = 0.0
        c_probe.clients.append(
            ClientScheduleRow(
                arrival_order=99,
                client_id="PROBE",
                client_name="Probe Clean",
                lives=1,
                arrival_date=probe_date,
                insurer="Insurer 1",
                hr_template_selected=True,
                hr_template_dispatch_date=dt.date(2027, 2, 15),
            )
        )
        res = run_simulation(c_probe)
        probe_out = next(x for x in res.client_outcomes if x.client_id == "PROBE")
        assert probe_out.ecards_by_deadline == expected_saved


# ---------------------------------------------------------------------------
# 5. All 11 Mandatory Input Sensitivity Tests (MASTER_Instruction.md Section 14D)
# ---------------------------------------------------------------------------


def test_all_11_mandatory_sensitivity_mutations_and_multi_change():
    base_cfg = load_default_config()
    base_sim = run_simulation(base_cfg)
    base_ecards = base_sim.ecards_on_policy_start

    # 1. Permanent associates: 6 -> 8 (increases e-cards)
    c1 = base_cfg.clone()
    c1.permanent_associates = 8
    r1 = run_simulation(c1)
    assert_all_invariants(r1)
    assert r1.ecards_on_policy_start > base_ecards

    # 2. Productivity: 300 -> 250 (decreases e-cards)
    c2 = base_cfg.clone()
    c2.base_productivity = 250
    r2 = run_simulation(c2)
    assert_all_invariants(r2)
    assert r2.ecards_on_policy_start < base_ecards

    # 3. Initial error rate: 15% -> 20% (decreases e-cards)
    c3 = base_cfg.clone()
    c3.initial_error_rate = 0.20
    r3 = run_simulation(c3)
    assert_all_invariants(r3)
    assert r3.ecards_on_policy_start < base_ecards

    # 4. Error detection rate: 80% -> 90% (reduces slower missed rejections, non-negative impact & valid invariants)
    c4 = base_cfg.clone()
    c4.error_detection_rate = 0.90
    r4 = run_simulation(c4)
    assert_all_invariants(r4)

    # 5. Endorsement TAT: 4 days -> 3 days (non-decreasing e-cards)
    c5 = base_cfg.clone()
    c5.endorsement_tat = 3
    r5 = run_simulation(c5)
    assert_all_invariants(r5)
    assert r5.ecards_on_policy_start >= base_ecards

    # 6. HR correction TAT: 3 days -> 2 days (faster returns: Client A's 18 Mar caught return 20 Mar!)
    c6 = base_cfg.clone()
    c6.hr_correction_tat = 2
    r6 = run_simulation(c6)
    assert_all_invariants(r6)
    assert r6.ecards_on_policy_start != base_ecards or r6.daily_rows[-1].awaiting_hr_from_caught <= base_sim.daily_rows[-1].awaiting_hr_from_caught

    # 7. Contract associates: 0 -> 5 (increases e-cards & incurs positive cost)
    c7 = base_cfg.clone()
    c7.contract_count = 5
    c7.contract_decision_date = dt.date(2027, 2, 15)
    r7 = run_simulation(c7)
    assert_all_invariants(r7)
    assert r7.ecards_on_policy_start > base_ecards
    assert r7.total_contract_cost_inr > 0

    # 8. Automation productivity: 450 -> 500 (compare with automation enabled at 450 vs 500)
    c8_450 = base_cfg.clone()
    c8_450.automation_enabled = True
    c8_450.automation_request_date = dt.date(2027, 2, 15)
    r8_450 = run_simulation(c8_450)
    assert_all_invariants(r8_450)

    c8_500 = c8_450.clone()
    c8_500.automation_productivity = 500
    r8_500 = run_simulation(c8_500)
    assert_all_invariants(r8_500)
    assert r8_500.ecards_on_policy_start > r8_450.ecards_on_policy_start

    # 9. Client A lives: 12,000 -> 13,000 (portfolio becomes 46,000, missed increases)
    c9 = base_cfg.clone()
    for cl in c9.clients:
        if cl.client_id == "A":
            cl.lives = 13_000
    r9 = run_simulation(c9)
    assert_all_invariants(r9)
    assert r9.total_portfolio_lives == 46_000
    assert r9.missed_lives_on_policy_start > base_sim.missed_lives_on_policy_start

    # 10. Client A arrival: 18 Mar -> 19 Mar (1 fewer working day before 27 Mar -> reduces e-cards)
    c10 = base_cfg.clone()
    for cl in c10.clients:
        if cl.client_id == "A":
            cl.arrival_date = dt.date(2027, 3, 19)
    r10 = run_simulation(c10)
    assert_all_invariants(r10)
    assert r10.ecards_on_policy_start < base_ecards

    # 11. HR template error rate: 6% -> 8% (with templates applied on A, B, C)
    c11_6 = base_cfg.clone()
    for cl in c11_6.clients:
        if cl.client_id in {"A", "B", "C"}:
            cl.hr_template_selected = True
            cl.hr_template_dispatch_date = dt.date(2027, 2, 15)
    r11_6 = run_simulation(c11_6)
    assert_all_invariants(r11_6)

    c11_8 = c11_6.clone()
    c11_8.hr_template_error_rate = 0.08
    r11_8 = run_simulation(c11_8)
    assert_all_invariants(r11_8)
    assert r11_8.ecards_on_policy_start < r11_6.ecards_on_policy_start

    # Simultaneous multi-input change test
    cmulti = base_cfg.clone()
    cmulti.permanent_associates = 7
    cmulti.contract_count = 6
    cmulti.contract_decision_date = dt.date(2027, 2, 20)
    cmulti.automation_enabled = True
    cmulti.automation_request_date = dt.date(2027, 3, 2)
    for cl in cmulti.clients:
        if cl.client_id in {"A", "B"}:
            cl.hr_template_selected = True
            cl.hr_template_dispatch_date = dt.date(2027, 3, 1)
    rmulti = run_simulation(cmulti)
    assert_all_invariants(rmulti)


# ---------------------------------------------------------------------------
# 6. All 14 Mandatory Edge-Case & Invalid-Input Tests (MASTER_Instruction.md Section 14E)
# ---------------------------------------------------------------------------


def test_boundary_rates_and_staffing_edge_cases():
    # Max 10 contract associates
    c_max = load_default_config()
    c_max.contract_count = 10
    c_max.contract_decision_date = dt.date(2027, 2, 15)
    r_max = run_simulation(c_max)
    assert_all_invariants(r_max)

    # Zero initial errors, 100% errors, 0% detection, 100% detection
    for err, det in [(0.0, 0.8), (1.0, 0.8), (0.15, 0.0), (0.15, 1.0), (1.0, 0.0), (1.0, 1.0)]:
        cfg = load_default_config()
        cfg.initial_error_rate = err
        cfg.error_detection_rate = det
        res = run_simulation(cfg)
        assert_all_invariants(res)

    # Empty client schedule
    c_empty = load_default_config()
    c_empty.clients = []
    r_empty = run_simulation(c_empty)
    assert_all_invariants(r_empty)
    assert r_empty.total_portfolio_lives == 0
    assert r_empty.ecards_on_policy_start == 0

    # Zero productivity
    c_zero_prod = load_default_config()
    c_zero_prod.base_productivity = 0
    r_zero_prod = run_simulation(c_zero_prod)
    assert_all_invariants(r_zero_prod)
    assert r_zero_prod.ecards_on_policy_start == 0
    assert r_zero_prod.missed_lives_on_policy_start == 45_000

    # Late automation request (requested 25 Mar -> goes live after 1 Apr -> identical to baseline)
    c_late_auto = load_default_config()
    c_late_auto.automation_enabled = True
    c_late_auto.automation_request_date = dt.date(2027, 3, 25)
    r_late_auto = run_simulation(c_late_auto)
    assert_all_invariants(r_late_auto)
    assert r_late_auto.ecards_on_policy_start == 31_710

    # Ineligible HR template (Client D arrives 15 Feb, dispatched 15 Feb -> 0 days lead < 7 days -> 15% applies, NOT 6%!)
    c_inelig = load_default_config()
    c_inelig.clients[0].hr_template_selected = True
    c_inelig.clients[0].hr_template_dispatch_date = dt.date(2027, 2, 15)
    r_inelig = run_simulation(c_inelig)
    assert_all_invariants(r_inelig)
    assert not r_inelig.client_outcomes[0].hr_template_eligible
    assert r_inelig.client_outcomes[0].effective_error_rate == 0.15
    assert any(iss.code == "INELIGIBLE_HR_TEMPLATE" for iss in r_inelig.validation_issues)


def test_invalid_inputs_raise_explicit_validation_errors():
    # Duplicate client IDs
    c_dup = load_default_config()
    c_dup.clients[1].client_id = c_dup.clients[0].client_id
    with pytest.raises(ValueError, match="DUPLICATE_CLIENT_ID"):
        run_simulation(c_dup)

    # Negative lives
    c_neg = load_default_config()
    c_neg.clients[0].lives = -100
    with pytest.raises(ValueError, match="NEGATIVE_CLIENT_LIVES"):
        run_simulation(c_neg)

    # Arrival before start date
    c_early = load_default_config()
    c_early.clients[0].arrival_date = dt.date(2027, 2, 10)
    with pytest.raises(ValueError, match="ARRIVAL_BEFORE_START_DATE"):
        run_simulation(c_early)

    # >10 contract associates
    c_over_hire = load_default_config()
    c_over_hire.contract_count = 11
    with pytest.raises(ValueError, match="CONTRACT_CAP_EXCEEDED"):
        run_simulation(c_over_hire)

    # >5 HR templates
    c_over_tmpl = load_default_config()
    for i in range(6):
        c_over_tmpl.clients[5 + i].hr_template_selected = True
        c_over_tmpl.clients[5 + i].hr_template_dispatch_date = dt.date(2027, 2, 15)
    with pytest.raises(ValueError, match="HR_TEMPLATE_CAP_EXCEEDED"):
        run_simulation(c_over_tmpl)

    # Staggered tranches exceeding 10 total
    c_tr = load_default_config()
    c_tr.contract_tranches = [
        ContractTranche(6, dt.date(2027, 2, 15)),
        ContractTranche(5, dt.date(2027, 2, 22)),
    ]
    with pytest.raises(ValueError, match="CONTRACT_CAP_EXCEEDED"):
        run_simulation(c_tr)
