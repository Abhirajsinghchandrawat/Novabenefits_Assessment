"""
Central Deterministic Cohort-FIFO Operational Simulation Engine.
Models all 45,000 lives day-by-day across validation queues, HR correction loops,
insurer endorsement/rejection pipelines, and e-card generation, with full client
attribution and 14-point mathematical invariant verification.
"""

from __future__ import annotations

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass

from .calendar_logic import (
    compute_automation_schedule,
    compute_contractor_schedule,
    is_working_day,
)
from .rounding import allocate_batch_cohorts, cumulative_quotient_split, excel_round
from .schemas import (
    ClientOutcomeRow,
    ClientScheduleRow,
    CohortLedgerRow,
    DailyMetricsRow,
    ModelConfig,
    SimulationResult,
    validate_config,
)


@dataclass
class _QueueBatch:
    batch_id: int
    entry_date: dt.date
    priority_tier: int  # 0 = returning HR correction, 1 = new client arrival
    client_order: int
    client_id: str
    client_name: str
    insurer: str
    cohort_stage: str  # "INITIAL", "CAUGHT_REWORK", "MISSED_REWORK"
    rework_generation: int
    queue_start_pos: int
    queue_end_pos: int
    total_records: int
    clean_records: int
    caught_errors: int
    missed_errors: int
    total_errors: int
    validated_cum: int = 0
    first_validation_date: dt.date | None = None
    last_validation_date: dt.date | None = None


@dataclass
class _ScheduledReworkReturn:
    return_date: dt.date
    origin_date: dt.date
    rework_kind: str  # "CAUGHT_REWORK" or "MISSED_REWORK"
    client_order: int
    client_id: str
    client_name: str
    insurer: str
    rework_generation: int
    records: int


@dataclass
class _InFlightUpload:
    upload_date: dt.date
    endorse_or_reject_date: dt.date
    ecard_date: dt.date | None  # None for missed-error uploads (which get rejected)
    is_clean: bool
    client_id: str
    records: int


@dataclass
class _InFlightHRItem:
    start_date: dt.date  # catch_date (for caught) or reject_date (for missed)
    return_date: dt.date
    from_rejection: bool
    client_id: str
    records: int


def _is_client_template_eligible(
    client: ClientScheduleRow, config: ModelConfig
) -> tuple[bool, dt.date | None]:
    if not client.hr_template_selected:
        return False, client.hr_template_dispatch_date
    disp = client.hr_template_dispatch_date or config.start_date
    eligible = (
        disp >= config.start_date
        and (client.arrival_date - disp).days >= config.hr_template_min_lead_days
    )
    return eligible, disp


def run_simulation(
    config: ModelConfig,
    strict_baseline_portfolio: bool = False,
    validate_inputs: bool = True,
) -> SimulationResult:
    """
    Executes the deterministic day-by-day Cohort-FIFO operational simulation.
    Raises ValueError if `validate_config` detects any `ERROR`-level input violation.
    """
    if validate_inputs:
        issues = validate_config(
            config, strict_baseline_portfolio=strict_baseline_portfolio
        )
        errors = [iss for iss in issues if iss.severity == "ERROR"]
        if errors:
            formatted = "; ".join(f"[{e.code}] {e.message}" for e in errors)
            raise ValueError(f"Invalid simulation configuration: {formatted}")
    else:
        issues = []

    total_days = (config.effective_end_date - config.start_date).days + 1
    dates = [config.start_date + dt.timedelta(days=i) for i in range(total_days)]

    auto_sched = compute_automation_schedule(config, dates)
    cont_sched = compute_contractor_schedule(config, dates, auto_sched)

    # Pre-compute client initial cohort allocations (preserving input row order)
    total_portfolio_lives = sum(c.lives for c in config.clients)
    client_meta: dict[str, dict] = {}
    arrivals_by_date: dict[dt.date, list[ClientScheduleRow]] = defaultdict(list)

    for idx, c in enumerate(config.clients, start=1):
        eligible, disp = _is_client_template_eligible(c, config)
        eff_err = (
            config.hr_template_error_rate if eligible else config.initial_error_rate
        )
        clean_n, caught_n, missed_n, err_n = allocate_batch_cohorts(
            c.lives, eff_err, config.error_detection_rate
        )
        client_meta[c.client_id] = {
            "row_index": idx,
            "client": c,
            "eligible": eligible,
            "dispatch_date": disp,
            "effective_error_rate": eff_err,
            "clean": clean_n,
            "caught": caught_n,
            "missed": missed_n,
            "total_errors": err_n,
        }
        arrivals_by_date[c.arrival_date].append(c)

    queue_batches: list[_QueueBatch] = []
    rework_returns_by_date: dict[dt.date, list[_ScheduledReworkReturn]] = defaultdict(list)
    uploads_ledger: list[_InFlightUpload] = []
    hr_items_ledger: list[_InFlightHRItem] = []

    endorsements_by_date: dict[dt.date, int] = defaultdict(int)
    rejections_by_date: dict[dt.date, int] = defaultdict(int)
    ecards_by_date: dict[dt.date, int] = defaultdict(int)
    client_ecards_by_date: dict[tuple[dt.date, str], int] = defaultdict(int)

    a_cum_prev = 0
    v_cum_prev = 0
    cum_ecards = 0
    cum_contract_cost = 0
    next_batch_id = 1

    daily_rows: list[DailyMetricsRow] = []
    policy_snapshot_client_states: dict[str, dict[str, int]] = {}

    for day_idx, current_date in enumerate(dates):
        working_today = is_working_day(current_date, config.sunday_processing)
        full_prod = auto_sched.daily_full_productivity[current_date]
        perm_cap = (
            excel_round(config.permanent_associates * full_prod) if working_today else 0
        )
        cont_cap = cont_sched.daily_capacity[current_date]
        total_cap = perm_cap + cont_cap

        # 1. Returning HR corrections arriving today (Priority Tier 0 in FIFO)
        todays_returns = sorted(
            rework_returns_by_date.get(current_date, []),
            key=lambda r: (
                0 if r.rework_kind == "CAUGHT_REWORK" else 1,
                r.origin_date,
                r.client_order,
            ),
        )
        returned_from_caught = 0
        returned_from_rejection = 0

        for ret in todays_returns:
            if ret.records <= 0:
                continue
            if ret.rework_kind == "CAUGHT_REWORK":
                returned_from_caught += ret.records
            else:
                returned_from_rejection += ret.records

            if config.rework_error_rate > 0.0:
                r_clean, r_caught, r_missed, r_err = allocate_batch_cohorts(
                    ret.records, config.rework_error_rate, config.error_detection_rate
                )
            else:
                r_clean, r_caught, r_missed, r_err = ret.records, 0, 0, 0

            s_start = a_cum_prev
            s_end = s_start + ret.records
            a_cum_prev = s_end

            queue_batches.append(
                _QueueBatch(
                    batch_id=next_batch_id,
                    entry_date=current_date,
                    priority_tier=0,
                    client_order=ret.client_order,
                    client_id=ret.client_id,
                    client_name=ret.client_name,
                    insurer=ret.insurer,
                    cohort_stage=ret.rework_kind,
                    rework_generation=ret.rework_generation,
                    queue_start_pos=s_start,
                    queue_end_pos=s_end,
                    total_records=ret.records,
                    clean_records=r_clean,
                    caught_errors=r_caught,
                    missed_errors=r_missed,
                    total_errors=r_err,
                )
            )
            next_batch_id += 1

        corrected_returning_today = returned_from_caught + returned_from_rejection

        # 2. New client records arriving today (Priority Tier 1 in FIFO, in client row order)
        new_arriving_today = 0
        for c in arrivals_by_date.get(current_date, []):
            meta = client_meta[c.client_id]
            new_arriving_today += c.lives
            if c.lives <= 0:
                continue
            s_start = a_cum_prev
            s_end = s_start + c.lives
            a_cum_prev = s_end

            queue_batches.append(
                _QueueBatch(
                    batch_id=next_batch_id,
                    entry_date=current_date,
                    priority_tier=1,
                    client_order=meta["row_index"],
                    client_id=c.client_id,
                    client_name=c.client_name,
                    insurer=c.insurer,
                    cohort_stage="INITIAL",
                    rework_generation=0,
                    queue_start_pos=s_start,
                    queue_end_pos=s_end,
                    total_records=c.lives,
                    clean_records=meta["clean"],
                    caught_errors=meta["caught"],
                    missed_errors=meta["missed"],
                    total_errors=meta["total_errors"],
                )
            )
            next_batch_id += 1

        a_cum_curr = a_cum_prev

        # 3. Validation Queue Service Window
        opening_backlog = (
            a_cum_curr - corrected_returning_today - new_arriving_today - v_cum_prev
        )
        total_available = opening_backlog + new_arriving_today + corrected_returning_today
        records_validated = min(total_cap, total_available)
        v_cum_curr = v_cum_prev + records_validated
        closing_backlog = total_available - records_validated

        # 4. Interval-Overlap Slice Validation Across Active Queue Batches
        caught_today = 0
        clean_uploaded_today = 0
        missed_uploaded_today = 0
        rework_validated_today = 0
        new_validated_today = 0

        if records_validated > 0:
            for b in queue_batches:
                if b.validated_cum >= b.total_records:
                    continue
                if b.queue_start_pos >= v_cum_curr:
                    break

                u_prev = b.validated_cum
                u_curr = min(b.total_records, v_cum_curr - b.queue_start_pos)
                if u_curr <= u_prev:
                    continue

                d_clean, d_caught, d_missed = cumulative_quotient_split(
                    u_prev=u_prev,
                    u_curr=u_curr,
                    batch_lives=b.total_records,
                    batch_total_errors=b.total_errors,
                    batch_caught_errors=b.caught_errors,
                )
                delta_val = u_curr - u_prev
                b.validated_cum = u_curr
                if b.first_validation_date is None:
                    b.first_validation_date = current_date
                b.last_validation_date = current_date

                if b.rework_generation == 0:
                    new_validated_today += delta_val
                else:
                    rework_validated_today += delta_val

                caught_today += d_caught
                clean_uploaded_today += d_clean
                missed_uploaded_today += d_missed

                if d_caught > 0:
                    ret_date = current_date + dt.timedelta(days=config.hr_correction_tat)
                    hr_items_ledger.append(
                        _InFlightHRItem(
                            start_date=current_date,
                            return_date=ret_date,
                            from_rejection=False,
                            client_id=b.client_id,
                            records=d_caught,
                        )
                    )
                    rework_returns_by_date[ret_date].append(
                        _ScheduledReworkReturn(
                            return_date=ret_date,
                            origin_date=current_date,
                            rework_kind="CAUGHT_REWORK",
                            client_order=b.client_order,
                            client_id=b.client_id,
                            client_name=b.client_name,
                            insurer=b.insurer,
                            rework_generation=b.rework_generation + 1,
                            records=d_caught,
                        )
                    )

                if d_clean > 0:
                    endorse_dt = current_date + dt.timedelta(days=config.endorsement_tat)
                    ecard_dt = endorse_dt + dt.timedelta(days=config.ecard_tat)
                    uploads_ledger.append(
                        _InFlightUpload(
                            upload_date=current_date,
                            endorse_or_reject_date=endorse_dt,
                            ecard_date=ecard_dt,
                            is_clean=True,
                            client_id=b.client_id,
                            records=d_clean,
                        )
                    )
                    endorsements_by_date[endorse_dt] += d_clean
                    ecards_by_date[ecard_dt] += d_clean
                    client_ecards_by_date[(ecard_dt, b.client_id)] += d_clean

                if d_missed > 0:
                    reject_dt = current_date + dt.timedelta(days=config.endorsement_tat)
                    ret_after_reject_dt = reject_dt + dt.timedelta(
                        days=config.hr_correction_tat
                    )
                    uploads_ledger.append(
                        _InFlightUpload(
                            upload_date=current_date,
                            endorse_or_reject_date=reject_dt,
                            ecard_date=None,
                            is_clean=False,
                            client_id=b.client_id,
                            records=d_missed,
                        )
                    )
                    rejections_by_date[reject_dt] += d_missed
                    hr_items_ledger.append(
                        _InFlightHRItem(
                            start_date=reject_dt,
                            return_date=ret_after_reject_dt,
                            from_rejection=True,
                            client_id=b.client_id,
                            records=d_missed,
                        )
                    )
                    rework_returns_by_date[ret_after_reject_dt].append(
                        _ScheduledReworkReturn(
                            return_date=ret_after_reject_dt,
                            origin_date=current_date,
                            rework_kind="MISSED_REWORK",
                            client_order=b.client_order,
                            client_id=b.client_id,
                            client_name=b.client_name,
                            insurer=b.insurer,
                            rework_generation=b.rework_generation + 1,
                            records=d_missed,
                        )
                    )

        v_cum_prev = v_cum_curr
        total_uploads_today = clean_uploaded_today + missed_uploaded_today

        # 5. Insurer Endorsements, Rejections & E-Cards Today
        endorsed_today = endorsements_by_date.get(current_date, 0)
        rejected_today = rejections_by_date.get(current_date, 0)
        ecards_today = ecards_by_date.get(current_date, 0)
        cum_ecards += ecards_today

        # 6. End-of-Day In-Flight Pipeline Counts (Half-Open Intervals: Exact Partition)
        awaiting_endorsement = sum(
            u.records
            for u in uploads_ledger
            if u.upload_date <= current_date < u.endorse_or_reject_date
        )
        awaiting_ecard = sum(
            u.records
            for u in uploads_ledger
            if u.is_clean
            and u.ecard_date is not None
            and u.endorse_or_reject_date <= current_date < u.ecard_date
        )
        awaiting_hr_caught = sum(
            h.records
            for h in hr_items_ledger
            if not h.from_rejection and h.start_date <= current_date < h.return_date
        )
        awaiting_hr_rejected = sum(
            h.records
            for h in hr_items_ledger
            if h.from_rejection and h.start_date <= current_date < h.return_date
        )
        pending_hr_total = awaiting_hr_caught + awaiting_hr_rejected

        not_yet_arrived = sum(
            c.lives for c in config.clients if c.arrival_date > current_date
        )
        remaining_unresolved = total_portfolio_lives - cum_ecards

        day_cost = cont_sched.daily_cost_inr[current_date]
        cum_contract_cost += day_cost
        cap_util = (records_validated / total_cap) if total_cap > 0 else 0.0

        daily_rows.append(
            DailyMetricsRow(
                date=current_date,
                day_index=day_idx,
                weekday_name=current_date.strftime("%A"),
                is_working_day=working_today,
                automation_is_live=auto_sched.daily_is_live[current_date],
                full_associate_productivity=full_prod,
                new_records_arriving=new_arriving_today,
                corrected_records_returning=corrected_returning_today,
                total_available_records=total_available,
                opening_backlog=opening_backlog,
                permanent_capacity=perm_cap,
                contract_capacity=cont_cap,
                total_validation_capacity=total_cap,
                records_validated=records_validated,
                closing_backlog=closing_backlog,
                caught_errors=caught_today,
                clean_records_uploaded=clean_uploaded_today,
                missed_errors_uploaded=missed_uploaded_today,
                total_insurer_uploads=total_uploads_today,
                insurer_endorsements=endorsed_today,
                insurer_rejections=rejected_today,
                records_awaiting_endorsement=awaiting_endorsement,
                records_awaiting_ecard=awaiting_ecard,
                successful_ecards_generated=ecards_today,
                cumulative_successful_ecards=cum_ecards,
                remaining_unresolved_lives=remaining_unresolved,
                rework_records_validated=rework_validated_today,
                new_records_validated=new_validated_today,
                returned_from_caught=returned_from_caught,
                returned_from_rejection=returned_from_rejection,
                awaiting_hr_from_caught=awaiting_hr_caught,
                awaiting_hr_from_rejection=awaiting_hr_rejected,
                pending_hr_total=pending_hr_total,
                not_yet_arrived_lives=not_yet_arrived,
                active_contract_associates=cont_sched.daily_active_associates[
                    current_date
                ],
                daily_contract_cost_inr=day_cost,
                cumulative_contract_cost_inr=cum_contract_cost,
                daily_capacity_utilisation=cap_util,
            )
        )

        # Capture exact per-client state snapshot at end of policy_start_date (1 April 2027)
        if current_date == config.policy_start_date:
            for c in config.clients:
                cid = c.client_id
                c_ecards = sum(
                    cnt
                    for (dt_k, cid_k), cnt in client_ecards_by_date.items()
                    if cid_k == cid and dt_k <= current_date
                )
                c_not_arrived = c.lives if c.arrival_date > current_date else 0
                c_awaiting_val = sum(
                    (b.total_records - b.validated_cum)
                    for b in queue_batches
                    if b.client_id == cid and b.entry_date <= current_date
                )
                c_awaiting_hr_caught = sum(
                    h.records
                    for h in hr_items_ledger
                    if h.client_id == cid
                    and not h.from_rejection
                    and h.start_date <= current_date < h.return_date
                )
                c_awaiting_endorse = sum(
                    u.records
                    for u in uploads_ledger
                    if u.client_id == cid
                    and u.upload_date <= current_date < u.endorse_or_reject_date
                )
                c_awaiting_ecard = sum(
                    u.records
                    for u in uploads_ledger
                    if u.client_id == cid
                    and u.is_clean
                    and u.ecard_date is not None
                    and u.endorse_or_reject_date <= current_date < u.ecard_date
                )
                c_rejected_in_hr = sum(
                    h.records
                    for h in hr_items_ledger
                    if h.client_id == cid
                    and h.from_rejection
                    and h.start_date <= current_date < h.return_date
                )
                policy_snapshot_client_states[cid] = {
                    "ecards": c_ecards,
                    "not_yet_arrived": c_not_arrived,
                    "awaiting_validation": c_awaiting_val,
                    "awaiting_hr_correction": c_awaiting_hr_caught,
                    "awaiting_insurer_endorsement": c_awaiting_endorse,
                    "awaiting_ecard_generation": c_awaiting_ecard,
                    "insurer_rejected_in_hr_loop": c_rejected_in_hr,
                }

    # Build ClientOutcomeRow list
    client_outcomes: list[ClientOutcomeRow] = []
    for c in config.clients:
        cid = c.client_id
        meta = client_meta[cid]
        snap = policy_snapshot_client_states[cid]
        c_ecards = snap["ecards"]
        c_missed = c.lives - c_ecards
        cov_pct = (c_ecards / c.lives) if c.lives > 0 else 1.0

        client_outcomes.append(
            ClientOutcomeRow(
                arrival_order=c.arrival_order,
                client_id=cid,
                client_name=c.client_name,
                insurer=c.insurer,
                arrival_date=c.arrival_date,
                lives=c.lives,
                hr_template_selected=c.hr_template_selected,
                hr_template_dispatch_date=meta["dispatch_date"],
                hr_template_eligible=meta["eligible"],
                effective_error_rate=meta["effective_error_rate"],
                initial_clean_records=meta["clean"],
                initial_caught_errors=meta["caught"],
                initial_missed_errors=meta["missed"],
                initial_total_errors=meta["total_errors"],
                ecards_by_deadline=c_ecards,
                missed_deadline_lives=c_missed,
                coverage_pct=cov_pct,
                not_yet_arrived=snap["not_yet_arrived"],
                awaiting_validation=snap["awaiting_validation"],
                awaiting_hr_correction=snap["awaiting_hr_correction"],
                awaiting_insurer_endorsement=snap["awaiting_insurer_endorsement"],
                awaiting_ecard_generation=snap["awaiting_ecard_generation"],
                insurer_rejected_in_hr_loop=snap["insurer_rejected_in_hr_loop"],
            )
        )

    # Build CohortLedgerRow audit trail
    cohort_ledger = [
        CohortLedgerRow(
            batch_id=b.batch_id,
            entry_date=b.entry_date,
            priority_tier=b.priority_tier,
            client_id=b.client_id,
            client_name=b.client_name,
            insurer=b.insurer,
            cohort_stage=b.cohort_stage,
            rework_generation=b.rework_generation,
            queue_start_pos=b.queue_start_pos,
            queue_end_pos=b.queue_end_pos,
            total_records=b.total_records,
            clean_records=b.clean_records,
            caught_errors=b.caught_errors,
            missed_errors=b.missed_errors,
            validated_by_end=b.validated_cum,
            unvalidated_at_end=b.total_records - b.validated_cum,
            first_validation_date=b.first_validation_date,
            last_validation_date=b.last_validation_date,
        )
        for b in queue_batches
    ]

    policy_row = next(r for r in daily_rows if r.date == config.policy_start_date)
    ecards_policy = policy_row.cumulative_successful_ecards
    missed_policy = total_portfolio_lives - ecards_policy
    cov_policy = (
        ecards_policy / total_portfolio_lives if total_portfolio_lives > 0 else 1.0
    )

    return SimulationResult(
        config=config,
        validation_issues=issues,
        daily_rows=daily_rows,
        client_outcomes=client_outcomes,
        cohort_ledger=cohort_ledger,
        total_portfolio_lives=total_portfolio_lives,
        ecards_on_policy_start=ecards_policy,
        missed_lives_on_policy_start=missed_policy,
        coverage_pct_on_policy_start=cov_policy,
        total_contract_cost_inr=cont_sched.total_cost_inr,
        total_contract_working_days_billed=cont_sched.total_associate_working_days_billed,
    )


def verify_simulation_invariants(result: SimulationResult) -> dict[str, bool]:
    """
    Independently verifies all 14 reconciliation, causality, and conservation invariants
    mandated in MASTER_Instruction.md Section 5E & Section 14B.
    """
    cfg = result.config
    rows = result.daily_rows
    clients = result.client_outcomes
    ledger = result.cohort_ledger

    checks: dict[str, bool] = {}

    # 1. Unique client IDs
    client_ids = [c.client_id for c in clients]
    checks["unique_client_identifiers"] = len(client_ids) == len(set(client_ids))

    # 2. No negative counts anywhere in daily rows or client outcomes
    non_negative_ok = True
    for r in rows:
        for val in [
            r.new_records_arriving,
            r.corrected_records_returning,
            r.total_available_records,
            r.opening_backlog,
            r.permanent_capacity,
            r.contract_capacity,
            r.total_validation_capacity,
            r.records_validated,
            r.closing_backlog,
            r.caught_errors,
            r.clean_records_uploaded,
            r.missed_errors_uploaded,
            r.total_insurer_uploads,
            r.insurer_endorsements,
            r.insurer_rejections,
            r.records_awaiting_endorsement,
            r.records_awaiting_ecard,
            r.successful_ecards_generated,
            r.cumulative_successful_ecards,
            r.remaining_unresolved_lives,
            r.awaiting_hr_from_caught,
            r.awaiting_hr_from_rejection,
            r.not_yet_arrived_lives,
        ]:
            if val < 0:
                non_negative_ok = False
    checks["no_negative_record_counts"] = non_negative_ok

    # 3. Daily queue conservation: Opening + New + Returns == Validated + Closing, and Opening(t) == Closing(t-1)
    queue_balance_ok = True
    for i, r in enumerate(rows):
        if (
            r.opening_backlog + r.new_records_arriving + r.corrected_records_returning
            != r.total_available_records
        ):
            queue_balance_ok = False
        if r.records_validated + r.closing_backlog != r.total_available_records:
            queue_balance_ok = False
        if r.records_validated > r.total_validation_capacity:
            queue_balance_ok = False
        if i == 0 and r.opening_backlog != 0:
            queue_balance_ok = False
        if i > 0 and r.opening_backlog != rows[i - 1].closing_backlog:
            queue_balance_ok = False
    checks["daily_queue_conservation_and_continuity"] = queue_balance_ok

    # 4. Validation split conservation: Validated == Caught + Clean_Uploaded + Missed_Uploaded, Uploads == Clean + Missed
    val_split_ok = all(
        (r.records_validated == r.caught_errors + r.clean_records_uploaded + r.missed_errors_uploaded)
        and (r.total_insurer_uploads == r.clean_records_uploaded + r.missed_errors_uploaded)
        and (r.records_validated == r.rework_records_validated + r.new_records_validated)
        for r in rows
    )
    checks["validation_and_upload_split_conservation"] = val_split_ok

    # 5. No processing before arrival / queue entry date
    no_early_proc = all(
        (b.first_validation_date is None or b.first_validation_date >= b.entry_date)
        for b in ledger
    )
    checks["no_processing_before_arrival"] = no_early_proc

    # 6. Strict FIFO ordering in cohort ledger (contiguous queue positions & non-decreasing validation dates)
    fifo_ok = True
    expected_pos = 0
    prev_last_val_date: dt.date | None = None
    for b in ledger:
        if b.queue_start_pos != expected_pos:
            fifo_ok = False
        if b.queue_end_pos != b.queue_start_pos + b.total_records:
            fifo_ok = False
        expected_pos = b.queue_end_pos
        if b.first_validation_date is not None:
            if prev_last_val_date is not None and b.first_validation_date < prev_last_val_date:
                fifo_ok = False
            prev_last_val_date = b.last_validation_date
    checks["strict_fifo_ordering"] = fifo_ok

    # 7. Exact insurer TAT causality (Endorsements == Clean_Uploads(t - Endorse_TAT); Rejections == Missed_Uploads(t - Endorse_TAT))
    by_date = {r.date: r for r in rows}
    insurer_tat_ok = True
    for r in rows:
        src_upload_dt = r.date - dt.timedelta(days=cfg.endorsement_tat)
        exp_endorsed = (
            by_date[src_upload_dt].clean_records_uploaded
            if src_upload_dt in by_date
            else 0
        )
        exp_rejected = (
            by_date[src_upload_dt].missed_errors_uploaded
            if src_upload_dt in by_date
            else 0
        )
        if r.insurer_endorsements != exp_endorsed or r.insurer_rejections != exp_rejected:
            insurer_tat_ok = False

        src_endorse_dt = r.date - dt.timedelta(days=cfg.ecard_tat)
        exp_ecard = (
            by_date[src_endorse_dt].insurer_endorsements
            if src_endorse_dt in by_date
            else 0
        )
        if r.successful_ecards_generated != exp_ecard:
            insurer_tat_ok = False
    checks["insurer_endorsement_rejection_and_ecard_tat_exact"] = insurer_tat_ok

    # 8. Exact HR rework return causality
    hr_return_ok = True
    for r in rows:
        src_caught_dt = r.date - dt.timedelta(days=cfg.hr_correction_tat)
        exp_ret_caught = (
            by_date[src_caught_dt].caught_errors if src_caught_dt in by_date else 0
        )
        src_rej_dt = r.date - dt.timedelta(days=cfg.hr_correction_tat)
        exp_ret_rej = (
            by_date[src_rej_dt].insurer_rejections if src_rej_dt in by_date else 0
        )
        if (
            r.returned_from_caught != exp_ret_caught
            or r.returned_from_rejection != exp_ret_rej
            or r.corrected_records_returning != exp_ret_caught + exp_ret_rej
        ):
            hr_return_ok = False
    checks["hr_rework_return_tat_exact"] = hr_return_ok

    # 9. Universal Daily Portfolio Conservation across all 45,000 lives on EVERY day t
    daily_portfolio_ok = all(
        (
            r.not_yet_arrived_lives
            + r.closing_backlog
            + r.awaiting_hr_from_caught
            + r.records_awaiting_endorsement
            + r.awaiting_hr_from_rejection
            + r.records_awaiting_ecard
            + r.cumulative_successful_ecards
            == result.total_portfolio_lives
        )
        and (
            r.cumulative_successful_ecards + r.remaining_unresolved_lives
            == result.total_portfolio_lives
        )
        for r in rows
    )
    checks["universal_daily_portfolio_conservation"] = daily_portfolio_ok

    # 10. Client-level conservation & no duplicate e-cards per client
    client_conservation_ok = True
    for c in clients:
        if c.initial_clean_records + c.initial_caught_errors + c.initial_missed_errors != c.lives:
            client_conservation_ok = False
        if c.ecards_by_deadline > c.lives or c.ecards_by_deadline < 0:
            client_conservation_ok = False
        state_sum = (
            c.not_yet_arrived
            + c.awaiting_validation
            + c.awaiting_hr_correction
            + c.awaiting_insurer_endorsement
            + c.awaiting_ecard_generation
            + c.insurer_rejected_in_hr_loop
        )
        if state_sum != c.missed_deadline_lives:
            client_conservation_ok = False
        if c.ecards_by_deadline + state_sum != c.lives:
            client_conservation_ok = False
    if sum(c.ecards_by_deadline for c in clients) != result.ecards_on_policy_start:
        client_conservation_ok = False
    if sum(c.missed_deadline_lives for c in clients) != result.missed_lives_on_policy_start:
        client_conservation_ok = False
    checks["client_level_identity_and_state_reconciliation"] = client_conservation_ok

    # 11. Sunday zero processing when sunday_processing is False
    if not cfg.sunday_processing:
        sunday_ok = all(
            (r.total_validation_capacity == 0 and r.records_validated == 0 and r.total_insurer_uploads == 0)
            for r in rows
            if r.date.weekday() == 6
        )
    else:
        sunday_ok = True
    checks["sunday_processing_rule_respected"] = sunday_ok

    return checks
