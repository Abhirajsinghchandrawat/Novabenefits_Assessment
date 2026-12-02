"""
Nova Renewal Rush 45K — Core Deterministic Operational Simulation Engine (Phase 2).
"""

from .calendar_logic import (
    AutomationSchedule,
    ContractorSchedule,
    compute_automation_schedule,
    compute_contractor_schedule,
    is_working_day,
)
from .critical_dates import CriticalDatesReport, PathwaySafeDates, compute_critical_dates
from .plan_b import ClientPlanBRow, PlanBReport, compute_plan_b_segmentation
from .rounding import (
    allocate_batch_cohorts,
    cumulative_quotient_split,
    excel_round,
)
from .schemas import (
    ClientOutcomeRow,
    ClientScheduleRow,
    CohortLedgerRow,
    ContractTranche,
    DailyMetricsRow,
    ModelConfig,
    SimulationResult,
    ValidationIssue,
    load_default_config,
    validate_config,
)
from .simulator import run_simulation, verify_simulation_invariants

__all__ = [
    "AutomationSchedule",
    "ClientOutcomeRow",
    "ClientPlanBRow",
    "ClientScheduleRow",
    "CohortLedgerRow",
    "ContractTranche",
    "ContractorSchedule",
    "CriticalDatesReport",
    "DailyMetricsRow",
    "ModelConfig",
    "PathwaySafeDates",
    "PlanBReport",
    "SimulationResult",
    "ValidationIssue",
    "allocate_batch_cohorts",
    "compute_automation_schedule",
    "compute_contractor_schedule",
    "compute_critical_dates",
    "compute_plan_b_segmentation",
    "cumulative_quotient_split",
    "excel_round",
    "is_working_day",
    "load_default_config",
    "run_simulation",
    "validate_config",
    "verify_simulation_invariants",
]
