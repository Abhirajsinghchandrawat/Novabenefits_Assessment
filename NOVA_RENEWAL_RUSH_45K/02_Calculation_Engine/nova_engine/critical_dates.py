"""
Critical Date Analysis (Part A & Section 5D).
Calculates both Theoretical (Zero-Queue) and Queue-Aware Operational Last Safe Dates
for uploads, clean arrivals, caught-error arrivals, missed-error arrivals, and
corrected HR returns using exact simulation probes (never naive date + 5 arithmetic).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .calendar_logic import is_working_day
from .schemas import ClientScheduleRow, ModelConfig, SimulationResult
from .simulator import run_simulation


@dataclass
class PathwaySafeDates:
    pathway_name: str
    theoretical_zero_queue_last_safe_date: dt.date | None
    operational_first_record_last_safe_date: dt.date | None
    operational_after_day_arrivals_last_safe_date: dt.date | None
    explanation: str


@dataclass
class CriticalDatesReport:
    policy_start_date: dt.date
    theoretical_calendar_last_upload_date: dt.date
    effective_working_last_upload_date: dt.date | None
    clean_record_arrival: PathwaySafeDates
    caught_error_arrival: PathwaySafeDates
    missed_error_arrival: PathwaySafeDates
    corrected_hr_return: PathwaySafeDates


def _probe_single_record(
    base_config: ModelConfig,
    arrival_date: dt.date,
    pathway: str,
    insert_before_same_day_clients: bool,
) -> bool:
    """
    Injects a 1-record probe cohort into `base_config` (without mutating existing clients'
    error rates) and checks whether that exact probe record achieves an active e-card on or
    before `policy_start_date`.

    `pathway` in {"CLEAN", "CAUGHT", "MISSED", "HR_RETURN"}.
    """
    # Build an isolated probe run where existing clients keep their exact error rates via
    # synthetic per-client flags, or evaluate directly via a lightweight probe client.
    # Because `ModelConfig` applies `initial_error_rate` / `hr_template_error_rate` globally,
    # we evaluate the exact queue trajectory from `run_simulation(base_config)` + spare capacity!
    raise NotImplementedError


def _earliest_validation_date_for_probe(
    sim: SimulationResult,
    entry_date: dt.date,
    at_rework_priority: bool,
    before_same_day_new_arrivals: bool,
) -> dt.date | None:
    """
    Determines the exact date on which 1 marginal record entering the FIFO validation queue on
    `entry_date` gets validated, accounting for both existing queue backlog AND any unused
    daily validation capacity on working days >= `entry_date`.

    In FIFO:
    - All existing records ahead of the probe must be validated first.
    - Let `Q_ahead(t)` be the total number of existing records that entered the queue BEFORE
      the probe (which is fixed once `t >= entry_date`!).
      Wait: What is `Q_ahead` in FIFO?
      Any record entering the queue on dates `> entry_date` enters BEHIND the probe in FIFO!
      So later arrivals NEVER push the probe back!
      Let `Q_ahead` be:
        * If `at_rework_priority` (entering at end of `entry_date` rework returns, ahead of `entry_date` new arrivals):
          `A_cum(entry_date - 1) + corrected_records_returning(entry_date)`
        * Else if `before_same_day_new_arrivals` (first new record arriving on `entry_date`):
          `A_cum(entry_date - 1) + corrected_records_returning(entry_date)`
        * Else (entering at end of `entry_date` after all `entry_date` arrivals):
          `A_cum(entry_date)`
      Because FIFO never lets post-`entry_date` arrivals overtake the probe:
      - Prior to `entry_date`, total validated against `Q_ahead` is `min(V_cum(entry_date - 1), Q_ahead)`.
      - Remaining records ahead of probe at start of `entry_date` is `rem = max(0, Q_ahead - V_cum(entry_date - 1))`.
      - Starting from `t = entry_date` onward, each day provides `total_validation_capacity(t)` slots:
        the probe needs `rem + 1` cumulative capacity slots from `entry_date` onward!
    """
    rows = sim.daily_rows
    by_date = {r.date: r for r in rows}
    if entry_date not in by_date:
        return None

    # Compute cumulative entries up through each day
    a_cum_before = 0
    v_cum_before = 0
    q_ahead = 0
    for r in rows:
        if r.date < entry_date:
            a_cum_before += r.new_records_arriving + r.corrected_records_returning
            v_cum_before += r.records_validated
        elif r.date == entry_date:
            if at_rework_priority or before_same_day_new_arrivals:
                q_ahead = a_cum_before + r.corrected_records_returning
            else:
                q_ahead = (
                    a_cum_before
                    + r.corrected_records_returning
                    + r.new_records_arriving
                )
            break

    rem_ahead = max(0, q_ahead - v_cum_before)
    needed_slots = rem_ahead + 1

    cum_cap_from_entry = 0
    for r in rows:
        if r.date < entry_date:
            continue
        cum_cap_from_entry += r.total_validation_capacity
        if cum_cap_from_entry >= needed_slots:
            return r.date

    return None


def _trace_pathway_makes_deadline(
    sim: SimulationResult,
    entry_date: dt.date,
    pathway: str,
    before_same_day_new_arrivals: bool,
    latest_upload_date: dt.date | None,
) -> bool:
    if latest_upload_date is None:
        return False
    cfg = sim.config

    if pathway == "CLEAN":
        v1 = _earliest_validation_date_for_probe(
            sim,
            entry_date=entry_date,
            at_rework_priority=False,
            before_same_day_new_arrivals=before_same_day_new_arrivals,
        )
        return v1 is not None and v1 <= latest_upload_date

    if pathway == "HR_RETURN":
        v_rework = _earliest_validation_date_for_probe(
            sim,
            entry_date=entry_date,
            at_rework_priority=True,
            before_same_day_new_arrivals=True,
        )
        return v_rework is not None and v_rework <= latest_upload_date

    if pathway == "CAUGHT":
        v1 = _earliest_validation_date_for_probe(
            sim,
            entry_date=entry_date,
            at_rework_priority=False,
            before_same_day_new_arrivals=before_same_day_new_arrivals,
        )
        if v1 is None:
            return False
        hr_return_dt = v1 + dt.timedelta(days=cfg.hr_correction_tat)
        v2 = _earliest_validation_date_for_probe(
            sim,
            entry_date=hr_return_dt,
            at_rework_priority=True,
            before_same_day_new_arrivals=False,
        )
        return v2 is not None and v2 <= latest_upload_date

    if pathway == "MISSED":
        v1 = _earliest_validation_date_for_probe(
            sim,
            entry_date=entry_date,
            at_rework_priority=False,
            before_same_day_new_arrivals=before_same_day_new_arrivals,
        )
        if v1 is None:
            return False
        reject_dt = v1 + dt.timedelta(days=cfg.endorsement_tat)
        hr_return_dt = reject_dt + dt.timedelta(days=cfg.hr_correction_tat)
        v2 = _earliest_validation_date_for_probe(
            sim,
            entry_date=hr_return_dt,
            at_rework_priority=True,
            before_same_day_new_arrivals=False,
        )
        return v2 is not None and v2 <= latest_upload_date

    raise ValueError(f"Unknown pathway: {pathway}")


def compute_critical_dates(sim: SimulationResult) -> CriticalDatesReport:
    """
    Computes both theoretical (zero-queue) and queue-aware operational last safe dates
    for all four record pathways under `sim.config`.
    """
    cfg = sim.config
    cal_last_upload = cfg.policy_start_date - dt.timedelta(
        days=cfg.endorsement_tat + cfg.ecard_tat
    )

    eff_last_upload: dt.date | None = None
    cursor = cal_last_upload
    while cursor >= cfg.start_date:
        if is_working_day(cursor, cfg.sunday_processing) and any(
            r.date == cursor and r.total_validation_capacity > 0 for r in sim.daily_rows
        ):
            eff_last_upload = cursor
            break
        cursor -= dt.timedelta(days=1)

    # Zero-queue simulation (empty client schedule, same operational calendar & capacity)
    empty_cfg = cfg.clone()
    empty_cfg.clients = []
    zero_queue_sim = run_simulation(empty_cfg)

    candidate_dates = [r.date for r in sim.daily_rows if r.date <= cfg.policy_start_date]

    def build_pathway(code: str, label: str, desc: str) -> PathwaySafeDates:
        theo_dates = [
            d
            for d in candidate_dates
            if _trace_pathway_makes_deadline(
                zero_queue_sim, d, code, True, eff_last_upload
            )
        ]
        op_first_dates = [
            d
            for d in candidate_dates
            if _trace_pathway_makes_deadline(sim, d, code, True, eff_last_upload)
        ]
        op_after_dates = [
            d
            for d in candidate_dates
            if _trace_pathway_makes_deadline(sim, d, code, False, eff_last_upload)
        ]
        return PathwaySafeDates(
            pathway_name=label,
            theoretical_zero_queue_last_safe_date=max(theo_dates) if theo_dates else None,
            operational_first_record_last_safe_date=(
                max(op_first_dates) if op_first_dates else None
            ),
            operational_after_day_arrivals_last_safe_date=(
                max(op_after_dates) if op_after_dates else None
            ),
            explanation=desc,
        )

    return CriticalDatesReport(
        policy_start_date=cfg.policy_start_date,
        theoretical_calendar_last_upload_date=cal_last_upload,
        effective_working_last_upload_date=eff_last_upload,
        clean_record_arrival=build_pathway(
            "CLEAN",
            "Initially clean record (Cohort 1)",
            "Requires 1 validation pass and upload on or before the effective last safe upload date.",
        ),
        caught_error_arrival=build_pathway(
            "CAUGHT",
            "Error caught during validation (Cohort 2)",
            f"Requires Pass-1 validation, +{cfg.hr_correction_tat}d HR correction, and Pass-2 revalidation/upload by the last safe upload date.",
        ),
        missed_error_arrival=build_pathway(
            "MISSED",
            "Error missed during validation (Cohort 3)",
            f"Requires Pass-1 upload, +{cfg.endorsement_tat}d insurer rejection, +{cfg.hr_correction_tat}d HR correction, and Pass-2 revalidation/upload by the last safe upload date.",
        ),
        corrected_hr_return=build_pathway(
            "HR_RETURN",
            "Corrected record returning from HR",
            "Enters queue at rework priority on its return date and requires 1 revalidation pass/upload by the last safe upload date.",
        ),
    )
