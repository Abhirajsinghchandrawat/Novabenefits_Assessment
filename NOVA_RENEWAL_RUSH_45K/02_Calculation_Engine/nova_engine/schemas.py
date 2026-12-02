"""
Typed schemas, editable model configuration, source-data loader, and input validation.
"""

from __future__ import annotations

import copy
import csv
import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd

DEFAULT_SOURCE_DIR = Path(__file__).resolve().parents[2] / "01_Source_Data"


@dataclass
class ClientScheduleRow:
    arrival_order: int
    client_id: str
    client_name: str
    lives: int
    arrival_date: dt.date
    insurer: str
    hr_template_selected: bool = False
    hr_template_dispatch_date: dt.date | None = None


@dataclass
class ContractTranche:
    count: int
    decision_date: dt.date


@dataclass
class ValidationIssue:
    severity: str  # "ERROR" or "WARNING"
    code: str
    message: str


@dataclass
class ModelConfig:
    # Timeline
    start_date: dt.date
    policy_start_date: dt.date
    contract_billing_end_date: dt.date
    simulation_end_date: dt.date | None = None  # Defaults to policy_start_date if None

    # Permanent Operations
    permanent_associates: int = 6
    base_productivity: int = 300
    sunday_processing: bool = False
    queue_discipline: str = "FIFO"  # "FIFO" or "LIFO" / "LARGEST_FIRST" / "DEADLINE_AWARE"

    # Data Quality & Rework
    initial_error_rate: float = 0.15
    error_detection_rate: float = 0.80
    hr_correction_tat: int = 3
    rework_error_rate: float = 0.0

    # Insurer Processing
    endorsement_tat: int = 4
    ecard_tat: int = 1

    # Lever 1: Contract Associates
    max_contract_associates: int = 10
    contract_count: int = 0
    contract_decision_date: dt.date | None = None
    contract_tranches: list[ContractTranche] = field(default_factory=list)
    contract_lead_days: int = 5
    contract_ramp_working_days: int = 6
    contract_ramp_multiplier: float = 0.50
    contract_full_multiplier: float = 1.00
    contract_daily_cost_inr: int = 1800

    # Lever 2: HR Validation Template
    hr_template_max_clients: int = 5
    hr_template_min_lead_days: int = 7
    hr_template_error_rate: float = 0.06

    # Lever 3: Bulk Validation Automation
    automation_enabled: bool = False
    automation_request_date: dt.date | None = None
    automation_earliest_build_start: dt.date = dt.date(2027, 3, 1)
    automation_build_working_days: int = 10
    automation_productivity: int = 450

    # Portfolio Reference Metadata
    valid_insurers: tuple[str, ...] = (
        "Insurer 1",
        "Insurer 2",
        "Insurer 3",
        "Insurer 4",
    )
    abc_annual_brokerage_inr: int = 12_000_000
    clients: list[ClientScheduleRow] = field(default_factory=list)

    def clone(self) -> "ModelConfig":
        return copy.deepcopy(self)

    @property
    def effective_end_date(self) -> dt.date:
        return self.simulation_end_date or self.policy_start_date

    def resolved_contract_tranches(self) -> list[ContractTranche]:
        """
        Returns active contract hiring tranches. Uses `contract_tranches` if populated;
        otherwise falls back to `(contract_count, contract_decision_date or start_date)`.
        """
        if self.contract_tranches:
            return [t for t in self.contract_tranches if t.count > 0]
        if self.contract_count > 0:
            dec_date = self.contract_decision_date or self.start_date
            return [ContractTranche(count=self.contract_count, decision_date=dec_date)]
        return []


@dataclass
class DailyMetricsRow:
    date: dt.date
    day_index: int
    weekday_name: str
    is_working_day: bool
    automation_is_live: bool
    full_associate_productivity: int

    # 20 Required Daily Calculations (MASTER_Instruction.md Section 5A)
    new_records_arriving: int               # 1
    corrected_records_returning: int        # 2
    total_available_records: int            # 3
    opening_backlog: int                    # 4
    permanent_capacity: int                 # 5
    contract_capacity: int                  # 6
    total_validation_capacity: int          # 7
    records_validated: int                  # 8
    closing_backlog: int                    # 9 (Records carried forward)
    caught_errors: int                      # 10
    clean_records_uploaded: int             # 11
    missed_errors_uploaded: int             # 12
    total_insurer_uploads: int              # 13
    insurer_endorsements: int               # 14
    insurer_rejections: int                 # 15
    records_awaiting_endorsement: int       # 16
    records_awaiting_ecard: int             # 17
    successful_ecards_generated: int        # 18
    cumulative_successful_ecards: int       # 19
    remaining_unresolved_lives: int         # 20

    # Additional Operational & Financial Audit Fields
    rework_records_validated: int
    new_records_validated: int
    returned_from_caught: int
    returned_from_rejection: int
    awaiting_hr_from_caught: int
    awaiting_hr_from_rejection: int
    pending_hr_total: int
    not_yet_arrived_lives: int
    active_contract_associates: int
    daily_contract_cost_inr: int
    cumulative_contract_cost_inr: int
    daily_capacity_utilisation: float


@dataclass
class ClientOutcomeRow:
    arrival_order: int
    client_id: str
    client_name: str
    insurer: str
    arrival_date: dt.date
    lives: int
    hr_template_selected: bool
    hr_template_dispatch_date: dt.date | None
    hr_template_eligible: bool
    effective_error_rate: float
    initial_clean_records: int
    initial_caught_errors: int
    initial_missed_errors: int
    initial_total_errors: int
    ecards_by_deadline: int
    missed_deadline_lives: int
    coverage_pct: float
    # End-of-deadline state breakdown (reconciles to missed_deadline_lives)
    not_yet_arrived: int
    awaiting_validation: int
    awaiting_hr_correction: int
    awaiting_insurer_endorsement: int
    awaiting_ecard_generation: int
    insurer_rejected_in_hr_loop: int


@dataclass
class CohortLedgerRow:
    batch_id: int
    entry_date: dt.date
    priority_tier: int
    client_id: str
    client_name: str
    insurer: str
    cohort_stage: str
    rework_generation: int
    queue_start_pos: int
    queue_end_pos: int
    total_records: int
    clean_records: int
    caught_errors: int
    missed_errors: int
    validated_by_end: int
    unvalidated_at_end: int
    first_validation_date: dt.date | None
    last_validation_date: dt.date | None


@dataclass
class SimulationResult:
    config: ModelConfig
    validation_issues: list[ValidationIssue]
    daily_rows: list[DailyMetricsRow]
    client_outcomes: list[ClientOutcomeRow]
    cohort_ledger: list[CohortLedgerRow]
    total_portfolio_lives: int
    ecards_on_policy_start: int
    missed_lives_on_policy_start: int
    coverage_pct_on_policy_start: float
    total_contract_cost_inr: int
    total_contract_working_days_billed: int

    def to_daily_dataframe(self) -> "pd.DataFrame":
        import pandas as pd

        return pd.DataFrame([vars(r) for r in self.daily_rows])

    def to_client_dataframe(self) -> "pd.DataFrame":
        import pandas as pd

        return pd.DataFrame([vars(r) for r in self.client_outcomes])

    def to_cohort_dataframe(self) -> "pd.DataFrame":
        import pandas as pd

        return pd.DataFrame([vars(r) for r in self.cohort_ledger])


def load_default_config(source_dir: Path | None = None) -> ModelConfig:
    """
    Loads the canonical 25-client schedule and operating parameters from `01_Source_Data/`.
    Zero hardcoded figures.
    """
    src = source_dir or DEFAULT_SOURCE_DIR
    params_path = src / "operating_parameters.json"
    clients_path = src / "clients_schedule.csv"

    with params_path.open("r", encoding="utf-8") as f:
        params = json.load(f)

    clients: list[ClientScheduleRow] = []
    with clients_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            clients.append(
                ClientScheduleRow(
                    arrival_order=int(row["arrival_order"]),
                    client_id=row["client_id"].strip(),
                    client_name=row["client_name"].strip(),
                    lives=int(row["lives"]),
                    arrival_date=dt.date.fromisoformat(row["arrival_date"].strip()),
                    insurer=row["insurer"].strip(),
                )
            )

    tl = params["timeline"]
    perm = params["permanent_operations"]
    dq = params["data_quality_and_rework"]
    ins = params["insurer_processing"]
    cont = params["levers"]["contract_associates"]
    tmpl = params["levers"]["hr_validation_template"]
    auto = params["levers"]["bulk_validation_automation"]

    start_date = dt.date.fromisoformat(tl["simulation_start_date"])
    return ModelConfig(
        start_date=start_date,
        policy_start_date=dt.date.fromisoformat(tl["policy_start_date"]),
        contract_billing_end_date=dt.date.fromisoformat(tl["contract_billing_end_date"]),
        permanent_associates=int(perm["permanent_associates"]),
        base_productivity=int(perm["productivity_per_associate_per_working_day"]),
        sunday_processing=bool(perm["sunday_processing_enabled"]),
        queue_discipline=str(perm["queue_discipline"]),
        initial_error_rate=float(dq["initial_error_rate"]),
        error_detection_rate=float(dq["error_detection_rate"]),
        hr_correction_tat=int(dq["hr_correction_tat_calendar_days"]),
        rework_error_rate=float(dq["rework_error_rate_on_revalidation"]),
        endorsement_tat=int(ins["upload_to_endorsement_tat_calendar_days"]),
        ecard_tat=int(ins["endorsement_to_ecard_tat_calendar_days"]),
        max_contract_associates=int(cont["max_hiring_limit"]),
        contract_count=int(cont["default_hired_count"]),
        contract_decision_date=start_date,
        contract_lead_days=int(cont["productive_lead_time_calendar_days"]),
        contract_ramp_working_days=int(cont["ramp_up_working_days"]),
        contract_ramp_multiplier=float(cont["ramp_up_productivity_multiplier"]),
        contract_full_multiplier=float(cont["full_productivity_multiplier"]),
        contract_daily_cost_inr=int(cont["cost_per_associate_per_working_day_inr"]),
        hr_template_max_clients=int(tmpl["max_clients_limit"]),
        hr_template_min_lead_days=int(tmpl["min_lead_time_calendar_days_before_arrival"]),
        hr_template_error_rate=float(tmpl["eligible_client_error_rate"]),
        automation_enabled=bool(auto["enabled_by_default"]),
        automation_request_date=None,
        automation_earliest_build_start=dt.date.fromisoformat(
            auto["earliest_build_start_date"]
        ),
        automation_build_working_days=int(auto["build_duration_working_days"]),
        automation_productivity=int(
            auto["post_automation_full_productivity_per_working_day"]
        ),
        valid_insurers=tuple(params["portfolio"]["valid_insurers"]),
        abc_annual_brokerage_inr=int(
            params["portfolio"]["abc_annual_brokerage_exposure_inr"]
        ),
        clients=clients,
    )


def validate_config(
    config: ModelConfig, strict_baseline_portfolio: bool = False
) -> list[ValidationIssue]:
    """
    Validates model configuration and client schedule, returning structured ERROR/WARNING issues.
    Never silently corrupts invalid inputs.
    """
    issues: list[ValidationIssue] = []

    if not isinstance(config.start_date, dt.date) or not isinstance(
        config.policy_start_date, dt.date
    ):
        issues.append(
            ValidationIssue("ERROR", "INVALID_TIMELINE_DATE", "Start and policy dates must be valid dates.")
        )
        return issues

    if config.policy_start_date < config.start_date:
        issues.append(
            ValidationIssue(
                "ERROR",
                "POLICY_BEFORE_START",
                f"policy_start_date ({config.policy_start_date}) cannot precede start_date ({config.start_date}).",
            )
        )

    if config.effective_end_date < config.policy_start_date:
        issues.append(
            ValidationIssue(
                "ERROR",
                "END_BEFORE_POLICY_START",
                f"simulation_end_date ({config.effective_end_date}) cannot precede policy_start_date ({config.policy_start_date}).",
            )
        )

    if config.permanent_associates < 0:
        issues.append(
            ValidationIssue("ERROR", "NEGATIVE_PERM_STAFF", "permanent_associates cannot be negative.")
        )

    if config.base_productivity < 0:
        issues.append(
            ValidationIssue("ERROR", "NEGATIVE_PRODUCTIVITY", "base_productivity cannot be negative.")
        )
    elif config.base_productivity == 0:
        issues.append(
            ValidationIssue("WARNING", "ZERO_PRODUCTIVITY", "base_productivity is 0; no records will be validated.")
        )

    for rate_name, val in [
        ("initial_error_rate", config.initial_error_rate),
        ("error_detection_rate", config.error_detection_rate),
        ("hr_template_error_rate", config.hr_template_error_rate),
        ("rework_error_rate", config.rework_error_rate),
    ]:
        if not (0.0 <= val <= 1.0):
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "RATE_OUT_OF_RANGE",
                    f"{rate_name} must be between 0.0 and 1.0, got {val}.",
                )
            )

    if config.hr_correction_tat < 1:
        issues.append(
            ValidationIssue("ERROR", "INVALID_HR_TAT", "hr_correction_tat must be >= 1 calendar day.")
        )
    if config.endorsement_tat < 1:
        issues.append(
            ValidationIssue("ERROR", "INVALID_ENDORSE_TAT", "endorsement_tat must be >= 1 calendar day.")
        )
    if config.ecard_tat < 0:
        issues.append(
            ValidationIssue("ERROR", "INVALID_ECARD_TAT", "ecard_tat cannot be negative.")
        )

    if config.queue_discipline not in {"FIFO"}:
        issues.append(
            ValidationIssue(
                "ERROR",
                "UNSUPPORTED_QUEUE_DISCIPLINE",
                f"Unsupported queue_discipline: {config.queue_discipline}.",
            )
        )

    # Contract hiring checks
    if config.contract_count < 0 or any(t.count < 0 for t in config.contract_tranches):
        issues.append(
            ValidationIssue("ERROR", "NEGATIVE_CONTRACT_STAFF", "Contract associate count cannot be negative.")
        )

    tranches = config.resolved_contract_tranches()
    total_contract = sum(t.count for t in tranches)
    if total_contract > config.max_contract_associates:
        issues.append(
            ValidationIssue(
                "ERROR",
                "CONTRACT_CAP_EXCEEDED",
                f"Total contract associates ({total_contract}) exceeds max limit ({config.max_contract_associates}).",
            )
        )
    for t in tranches:
        if t.decision_date < config.start_date:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "CONTRACT_DECISION_BEFORE_START",
                    f"Contract hiring decision date ({t.decision_date}) precedes simulation start ({config.start_date}).",
                )
            )

    if config.contract_lead_days < 0 or config.contract_ramp_working_days < 0:
        issues.append(
            ValidationIssue("ERROR", "NEGATIVE_CONTRACT_TIMING", "Contract lead/ramp days cannot be negative.")
        )
    if config.contract_daily_cost_inr < 0:
        issues.append(
            ValidationIssue("ERROR", "NEGATIVE_CONTRACT_COST", "contract_daily_cost_inr cannot be negative.")
        )

    # Automation checks
    if config.automation_enabled:
        if config.automation_request_date is None:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "MISSING_AUTOMATION_REQUEST_DATE",
                    "automation_enabled is True, but automation_request_date is None.",
                )
            )
        elif config.automation_request_date < config.start_date:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "AUTOMATION_REQUEST_BEFORE_START",
                    f"automation_request_date ({config.automation_request_date}) precedes start_date ({config.start_date}).",
                )
            )
    if config.automation_build_working_days < 0 or config.automation_productivity < 0:
        issues.append(
            ValidationIssue("ERROR", "INVALID_AUTOMATION_PARAMS", "Automation build days and productivity must be >= 0.")
        )

    # Client schedule checks
    if len(config.clients) == 0:
        issues.append(
            ValidationIssue("WARNING", "EMPTY_CLIENT_SCHEDULE", "Client schedule is empty (0 clients, 0 lives).")
        )

    seen_ids: set[str] = set()
    selected_templates = 0
    for c in config.clients:
        if not c.client_id or not c.client_id.strip():
            issues.append(
                ValidationIssue("ERROR", "EMPTY_CLIENT_ID", "Client ID cannot be empty.")
            )
        elif c.client_id in seen_ids:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "DUPLICATE_CLIENT_ID",
                    f"Duplicate client_id detected: '{c.client_id}'.",
                )
            )
        seen_ids.add(c.client_id)

        if c.lives < 0:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "NEGATIVE_CLIENT_LIVES",
                    f"Client '{c.client_id}' has negative lives ({c.lives}).",
                )
            )

        if not isinstance(c.arrival_date, dt.date):
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "INVALID_CLIENT_ARRIVAL_DATE",
                    f"Client '{c.client_id}' has an invalid arrival_date.",
                )
            )
        elif c.arrival_date < config.start_date:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "ARRIVAL_BEFORE_START_DATE",
                    f"Client '{c.client_id}' arrival_date ({c.arrival_date}) precedes start_date ({config.start_date}).",
                )
            )

        if config.valid_insurers and c.insurer not in config.valid_insurers:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "INVALID_INSURER",
                    f"Client '{c.client_id}' has unrecognized insurer '{c.insurer}'.",
                )
            )

        if c.hr_template_selected:
            selected_templates += 1
            disp = c.hr_template_dispatch_date or config.start_date
            if disp < config.start_date:
                issues.append(
                    ValidationIssue(
                        "ERROR",
                        "TEMPLATE_DISPATCH_BEFORE_START",
                        f"Client '{c.client_id}' HR template dispatch ({disp}) precedes start_date ({config.start_date}).",
                    )
                )
            elif isinstance(c.arrival_date, dt.date) and (c.arrival_date - disp).days < config.hr_template_min_lead_days:
                issues.append(
                    ValidationIssue(
                        "WARNING",
                        "INELIGIBLE_HR_TEMPLATE",
                        f"Client '{c.client_id}' HR template dispatched on {disp} is < {config.hr_template_min_lead_days} days before arrival ({c.arrival_date}); 6% rate will NOT apply.",
                    )
                )

    if selected_templates > config.hr_template_max_clients:
        issues.append(
            ValidationIssue(
                "ERROR",
                "HR_TEMPLATE_CAP_EXCEEDED",
                f"Selected {selected_templates} HR templates, exceeding max limit of {config.hr_template_max_clients}.",
            )
        )

    if strict_baseline_portfolio:
        if len(config.clients) != 25:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "BASELINE_CLIENT_COUNT_MISMATCH",
                    f"Baseline requires 25 unique clients, got {len(config.clients)}.",
                )
            )
        total_lives = sum(c.lives for c in config.clients if c.lives >= 0)
        if total_lives != 45_000:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    "BASELINE_LIVES_MISMATCH",
                    f"Baseline requires 45,000 total lives, got {total_lives}.",
                )
            )

    return issues
