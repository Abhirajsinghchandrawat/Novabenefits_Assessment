"""
CLI entry point to run the Nova Renewal Rush 45K operational simulation engine,
verify all mathematical invariants, inspect critical dates and Plan B segmentation,
and optionally export baseline audit CSVs.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nova_engine import (
    compute_critical_dates,
    compute_plan_b_segmentation,
    load_default_config,
    run_simulation,
    verify_simulation_invariants,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run Nova Renewal Rush 45K Operational Simulation Engine."
    )
    parser.add_argument(
        "--export-dir",
        type=Path,
        default=None,
        help="Optional directory to export daily_metrics.csv, client_outcomes.csv, and cohort_ledger.csv.",
    )
    args = parser.parse_args()

    cfg = load_default_config()
    result = run_simulation(cfg, strict_baseline_portfolio=True)
    invariants = verify_simulation_invariants(result)
    crit = compute_critical_dates(result)
    plan_b = compute_plan_b_segmentation(result)

    all_passed = all(invariants.values())
    summary = {
        "scenario": "Baseline (No Levers)",
        "total_portfolio_lives": result.total_portfolio_lives,
        "ecards_on_1_apr_2027": result.ecards_on_policy_start,
        "missed_lives_on_1_apr_2027": result.missed_lives_on_policy_start,
        "coverage_pct": round(result.coverage_pct_on_policy_start * 100, 2),
        "total_contract_cost_inr": result.total_contract_cost_inr,
        "critical_dates": {
            "last_safe_upload_date": str(crit.effective_working_last_upload_date),
            "clean_arrival_theoretical": str(
                crit.clean_record_arrival.theoretical_zero_queue_last_safe_date
            ),
            "clean_arrival_operational_first_record": str(
                crit.clean_record_arrival.operational_first_record_last_safe_date
            ),
            "clean_arrival_operational_full_day": str(
                crit.clean_record_arrival.operational_after_day_arrivals_last_safe_date
            ),
            "caught_error_theoretical": str(
                crit.caught_error_arrival.theoretical_zero_queue_last_safe_date
            ),
            "caught_error_operational_first_record": str(
                crit.caught_error_arrival.operational_first_record_last_safe_date
            ),
            "caught_error_operational_full_day": str(
                crit.caught_error_arrival.operational_after_day_arrivals_last_safe_date
            ),
            "missed_error_theoretical": str(
                crit.missed_error_arrival.theoretical_zero_queue_last_safe_date
            ),
            "missed_error_operational_first_record": str(
                crit.missed_error_arrival.operational_first_record_last_safe_date
            ),
            "missed_error_operational_full_day": str(
                crit.missed_error_arrival.operational_after_day_arrivals_last_safe_date
            ),
            "hr_return_theoretical": str(
                crit.corrected_hr_return.theoretical_zero_queue_last_safe_date
            ),
            "hr_return_operational_first_record": str(
                crit.corrected_hr_return.operational_first_record_last_safe_date
            ),
        },
        "plan_b_breakdown_on_1_apr": {
            "awaiting_validation": plan_b.awaiting_validation,
            "awaiting_hr_correction": plan_b.awaiting_hr_correction,
            "awaiting_insurer_endorsement": plan_b.awaiting_insurer_endorsement,
            "awaiting_ecard_generation": plan_b.awaiting_ecard_generation,
            "insurer_rejected_in_hr_loop": plan_b.insurer_rejected_in_hr_loop,
            "not_yet_arrived": plan_b.not_yet_arrived,
            "total_missed_reconciled": plan_b.total_missed_lives,
        },
        "all_invariants_passed": all_passed,
        "invariants": invariants,
    }
    print(json.dumps(summary, indent=2))

    if args.export_dir is not None:
        args.export_dir.mkdir(parents=True, exist_ok=True)
        result.to_daily_dataframe().to_csv(
            args.export_dir / "baseline_daily_metrics.csv", index=False
        )
        result.to_client_dataframe().to_csv(
            args.export_dir / "baseline_client_outcomes.csv", index=False
        )
        result.to_cohort_dataframe().to_csv(
            args.export_dir / "baseline_cohort_ledger.csv", index=False
        )


if __name__ == "__main__":
    main()
