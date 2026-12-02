"""
Calendar arithmetic, working-day rules, contractor ramp-up/billing schedules,
and bulk automation 10-working-day engineering build schedule.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .rounding import excel_round
from .schemas import ContractTranche, ModelConfig


@dataclass
class AutomationSchedule:
    enabled: bool
    request_date: dt.date | None
    build_start_date: dt.date | None
    last_build_working_day: dt.date | None
    first_live_working_day: dt.date | None
    daily_is_live: dict[dt.date, bool]
    daily_full_productivity: dict[dt.date, int]


@dataclass
class TrancheDetail:
    tranche_index: int
    count: int
    decision_date: dt.date
    eligible_calendar_date: dt.date
    first_productive_working_date: dt.date | None
    last_ramp_working_date: dt.date | None
    first_full_productivity_date: dt.date | None
    billed_working_days: int
    total_tranche_cost_inr: int


@dataclass
class ContractorSchedule:
    tranche_details: list[TrancheDetail]
    daily_active_associates: dict[dt.date, int]
    daily_capacity: dict[dt.date, int]
    daily_cost_inr: dict[dt.date, int]
    total_cost_inr: int
    total_associate_working_days_billed: int


def is_working_day(d: dt.date, sunday_processing: bool = False) -> bool:
    """Monday (0) through Saturday (5) are working days; Sunday (6) only if enabled."""
    if d.weekday() < 6:
        return True
    return bool(sunday_processing)


def compute_automation_schedule(
    config: ModelConfig, dates: list[dt.date]
) -> AutomationSchedule:
    """
    Computes the bulk validation automation build and go-live schedule.
    Per brief:
    - Build starts on MAX(request_date, 2027-03-01).
    - Build takes `automation_build_working_days` (10) Mon-Sat working days.
    - Automation is live once all 10 Mon-Sat build days have completed
      (earliest live working day: Friday, 12 March 2027).
    """
    if not config.automation_enabled or config.automation_request_date is None:
        return AutomationSchedule(
            enabled=False,
            request_date=None,
            build_start_date=None,
            last_build_working_day=None,
            first_live_working_day=None,
            daily_is_live={d: False for d in dates},
            daily_full_productivity={d: config.base_productivity for d in dates},
        )

    raw_build_start = max(
        config.automation_request_date, config.automation_earliest_build_start
    )

    # Product team build runs on Mon-Sat working days (weekday < 6)
    first_actual_build_day = raw_build_start
    while first_actual_build_day.weekday() == 6:
        first_actual_build_day += dt.timedelta(days=1)

    if config.automation_build_working_days == 0:
        last_build_day = None
        live_threshold_date = raw_build_start
    else:
        cursor = first_actual_build_day
        work_days_counted = 0
        while True:
            if cursor.weekday() < 6:
                work_days_counted += 1
                if work_days_counted == config.automation_build_working_days:
                    last_build_day = cursor
                    break
            cursor += dt.timedelta(days=1)
        live_threshold_date = last_build_day + dt.timedelta(days=1)

    first_live_workday = live_threshold_date
    while not is_working_day(first_live_workday, config.sunday_processing):
        first_live_workday += dt.timedelta(days=1)

    daily_is_live: dict[dt.date, bool] = {}
    daily_full_prod: dict[dt.date, int] = {}
    for d in dates:
        live = d >= live_threshold_date
        daily_is_live[d] = live
        daily_full_prod[d] = (
            config.automation_productivity if live else config.base_productivity
        )

    return AutomationSchedule(
        enabled=True,
        request_date=config.automation_request_date,
        build_start_date=first_actual_build_day,
        last_build_working_day=last_build_day,
        first_live_working_day=first_live_workday,
        daily_is_live=daily_is_live,
        daily_full_productivity=daily_full_prod,
    )


def compute_contractor_schedule(
    config: ModelConfig,
    dates: list[dt.date],
    auto_sched: AutomationSchedule,
) -> ContractorSchedule:
    """
    Computes daily contract associate capacity, ramp-up status, and billing costs
    through `contract_billing_end_date` (default: 31 March 2027).
    """
    tranches: list[ContractTranche] = config.resolved_contract_tranches()
    daily_active = {d: 0 for d in dates}
    daily_cap = {d: 0 for d in dates}
    daily_cost = {d: 0 for d in dates}
    tranche_details: list[TrancheDetail] = []

    total_cost = 0
    total_assoc_days_billed = 0

    if not dates:
        return ContractorSchedule([], daily_active, daily_cap, daily_cost, 0, 0)

    horizon_end = max(dates[-1], config.contract_billing_end_date)

    for idx, tr in enumerate(tranches, start=1):
        eligible_cal = tr.decision_date + dt.timedelta(days=config.contract_lead_days)
        first_prod: dt.date | None = None
        last_ramp: dt.date | None = None
        first_full: dt.date | None = None
        workday_counter = 0
        billed_days = 0
        tranche_cost = 0

        cursor = min(dates[0], eligible_cal)
        while cursor <= horizon_end:
            active_today = (
                eligible_cal <= cursor <= config.contract_billing_end_date
                and is_working_day(cursor, config.sunday_processing)
            )
            if active_today:
                workday_counter += 1
                billed_days += 1
                if workday_counter == 1:
                    first_prod = cursor
                if workday_counter <= config.contract_ramp_working_days:
                    last_ramp = cursor
                    mult = config.contract_ramp_multiplier
                else:
                    if first_full is None:
                        first_full = cursor
                    mult = config.contract_full_multiplier

                day_cost = tr.count * config.contract_daily_cost_inr
                tranche_cost += day_cost

                if cursor in daily_cap:
                    full_prod = auto_sched.daily_full_productivity[cursor]
                    cap_today = excel_round(tr.count * full_prod * mult)
                    daily_active[cursor] += tr.count
                    daily_cap[cursor] += cap_today
                    daily_cost[cursor] += day_cost

            cursor += dt.timedelta(days=1)

        total_cost += tranche_cost
        total_assoc_days_billed += billed_days * tr.count
        tranche_details.append(
            TrancheDetail(
                tranche_index=idx,
                count=tr.count,
                decision_date=tr.decision_date,
                eligible_calendar_date=eligible_cal,
                first_productive_working_date=first_prod,
                last_ramp_working_date=last_ramp,
                first_full_productivity_date=first_full,
                billed_working_days=billed_days,
                total_tranche_cost_inr=tranche_cost,
            )
        )

    return ContractorSchedule(
        tranche_details=tranche_details,
        daily_active_associates=daily_active,
        daily_capacity=daily_cap,
        daily_cost_inr=daily_cost,
        total_cost_inr=total_cost,
        total_associate_working_days_billed=total_assoc_days_billed,
    )
