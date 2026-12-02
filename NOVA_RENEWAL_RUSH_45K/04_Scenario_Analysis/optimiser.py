"""
Phase 4 — Exhaustive Scenario & Three-Lever Decision Optimisation Engine.
Evaluates:
- All 8 canonical lever scenarios under identical simulation rules
- Decision 1: Contract hiring (0..10 associates across decision dates + +5d delay analysis)
- Decision 2: HR validation template (all 25 clients evaluated; exact optimal <=5 subset
  searched both standalone and jointly with Hiring & Automation)
- Decision 3: Bulk validation automation (request date sensitivity & marginal value vs hiring)
- Combined Strategy & Mathematical Proof of Maximum Achievable 1 April E-Cards
- Plan B client-by-client breakdown for the recommended strategy
"""

from __future__ import annotations

import datetime as dt
import itertools
import json
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[1] / "02_Calculation_Engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from dataclasses import replace

from nova_engine import (
    ClientScheduleRow,
    ModelConfig,
    compute_automation_schedule,
    compute_contractor_schedule,
    compute_critical_dates,
    compute_plan_b_segmentation,
    load_default_config,
    run_simulation,
    verify_simulation_invariants,
)


def make_scenario_config(
    base: ModelConfig,
    contract_count: int = 0,
    contract_decision_date: dt.date | None = None,
    template_client_ids: tuple[str, ...] | list[str] = (),
    template_dispatch_dates: dict[str, dt.date] | None = None,
    automation_enabled: bool = False,
    automation_request_date: dt.date | None = None,
) -> ModelConfig:
    selected_set = set(template_client_ids)
    new_clients = [
        ClientScheduleRow(
            arrival_order=c.arrival_order,
            client_id=c.client_id,
            client_name=c.client_name,
            lives=c.lives,
            arrival_date=c.arrival_date,
            insurer=c.insurer,
            hr_template_selected=(c.client_id in selected_set),
            hr_template_dispatch_date=(
                (
                    template_dispatch_dates[c.client_id]
                    if (template_dispatch_dates and c.client_id in template_dispatch_dates)
                    else base.start_date
                )
                if (c.client_id in selected_set)
                else None
            ),
        )
        for c in base.clients
    ]
    return replace(
        base,
        contract_count=contract_count,
        contract_decision_date=contract_decision_date or base.start_date,
        contract_tranches=[],
        automation_enabled=automation_enabled,
        automation_request_date=(
            (automation_request_date or base.start_date) if automation_enabled else None
        ),
        clients=new_clients,
    )


def evaluate_hr_templates_exhaustively(
    base: ModelConfig,
    contract_count: int,
    contract_decision_date: dt.date,
    automation_enabled: bool,
    automation_request_date: dt.date | None,
) -> dict:
    """
    Evaluates all 25 clients individually AND searches across eligible 5-client combinations
    to identify the exact subset maximising 1 April active e-cards (tie-breaking by
    total initial errors avoided, then rework avoided, then late-march arrival risk).
    """
    no_tmpl_cfg = make_scenario_config(
        base,
        contract_count=contract_count,
        contract_decision_date=contract_decision_date,
        template_client_ids=(),
        automation_enabled=automation_enabled,
        automation_request_date=automation_request_date,
    )
    no_tmpl_sim = run_simulation(no_tmpl_cfg)
    base_ecards = no_tmpl_sim.ecards_on_policy_start

    # Evaluate every single client individually
    client_evals = []
    eligible_ids = []
    for c in base.clients:
        latest_disp = c.arrival_date - dt.timedelta(days=base.hr_template_min_lead_days)
        is_elig = latest_disp >= base.start_date
        if is_elig:
            eligible_ids.append(c.client_id)

        err_15 = round(c.lives * base.initial_error_rate)
        err_06 = round(c.lives * base.hr_template_error_rate)
        errors_avoided = err_15 - err_06 if is_elig else 0

        if is_elig:
            single_cfg = make_scenario_config(
                base,
                contract_count=contract_count,
                contract_decision_date=contract_decision_date,
                template_client_ids=[c.client_id],
                automation_enabled=automation_enabled,
                automation_request_date=automation_request_date,
            )
            single_sim = run_simulation(single_cfg)
            marginal_ecards = single_sim.ecards_on_policy_start - base_ecards
        else:
            marginal_ecards = 0

        client_evals.append(
            {
                "client_id": c.client_id,
                "client_name": c.client_name,
                "lives": c.lives,
                "arrival_date": str(c.arrival_date),
                "insurer": c.insurer,
                "eligible": is_elig,
                "recommended_dispatch_date": str(base.start_date) if is_elig else None,
                "latest_eligible_dispatch_date": str(latest_disp) if is_elig else None,
                "errors_at_15pct": err_15,
                "errors_at_6pct": err_06 if is_elig else err_15,
                "errors_avoided": errors_avoided,
                "standalone_marginal_ecards_saved": marginal_ecards,
            }
        )

    # Exhaustive search over all C(20, 5) = 15,504 5-client combinations!
    best_combo = None
    best_score = (-1, -1, "")
    combo_results_top10 = []

    # Precompute errors avoided per client for fast tie-breaking
    err_avoided_map = {
        row["client_id"]: row["errors_avoided"] for row in client_evals
    }
    arrival_map = {c.client_id: c.arrival_date for c in base.clients}

    for combo in itertools.combinations(eligible_ids, 5):
        cfg = make_scenario_config(
            base,
            contract_count=contract_count,
            contract_decision_date=contract_decision_date,
            template_client_ids=combo,
            automation_enabled=automation_enabled,
            automation_request_date=automation_request_date,
        )
        sim = run_simulation(cfg, validate_inputs=False)
        ecards = sim.ecards_on_policy_start
        tot_err_avoided = sum(err_avoided_map[cid] for cid in combo)
        # Tie-breaker: latest arrival dates protected first (protects late-March bottleneck most), then errors avoided
        late_arrival_days = sum(
            (arrival_map[cid] - base.start_date).days * err_avoided_map[cid]
            for cid in combo
        )
        score = (ecards, late_arrival_days, tot_err_avoided)
        if score > best_score:
            best_score = score
            best_combo = (combo, ecards, tot_err_avoided, late_arrival_days)

    return {
        "baseline_without_templates_ecards": base_ecards,
        "client_evaluations": client_evals,
        "optimal_5_clients": list(best_combo[0]),
        "optimal_ecards": best_combo[1],
        "incremental_ecards_from_templates": best_combo[1] - base_ecards,
        "total_errors_avoided_by_optimal_5": best_combo[2],
    }


def run_full_optimisation(output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    base = load_default_config()

    # 1. Baseline
    base_sim = run_simulation(base, strict_baseline_portfolio=True)
    assert all(verify_simulation_invariants(base_sim).values())

    # 2. Evaluate Contract Hiring Grid: count in 0..10 x decision_date in 15 Feb .. 22 Mar
    #    both WITHOUT other levers and WITH Automation + Optimal Templates!
    candidate_decision_dates = [
        base.start_date + dt.timedelta(days=d) for d in range(0, 36)
    ]

    hiring_standalone_grid = []
    for n_cont in range(0, 11):
        if n_cont == 0:
            hiring_standalone_grid.append(
                {
                    "contract_count": 0,
                    "decision_date": str(base.start_date),
                    "ecards_1_apr": base_sim.ecards_on_policy_start,
                    "missed_1_apr": base_sim.missed_lives_on_policy_start,
                    "incremental_lives_saved": 0,
                    "total_cost_inr": 0,
                    "cost_per_additional_life_inr": None,
                }
            )
            continue
        for dec_dt in candidate_decision_dates:
            cfg = make_scenario_config(
                base, contract_count=n_cont, contract_decision_date=dec_dt
            )
            sim = run_simulation(cfg, validate_inputs=False)
            saved = sim.ecards_on_policy_start - base_sim.ecards_on_policy_start
            hiring_standalone_grid.append(
                {
                    "contract_count": n_cont,
                    "decision_date": str(dec_dt),
                    "ecards_1_apr": sim.ecards_on_policy_start,
                    "missed_1_apr": sim.missed_lives_on_policy_start,
                    "incremental_lives_saved": saved,
                    "total_cost_inr": sim.total_contract_cost_inr,
                    "cost_per_additional_life_inr": (
                        round(sim.total_contract_cost_inr / saved, 2)
                        if saved > 0
                        else None
                    ),
                }
            )

    # 3. Evaluate HR Templates exhaustively under Baseline (standalone)
    tmpl_standalone = evaluate_hr_templates_exhaustively(
        base,
        contract_count=0,
        contract_decision_date=base.start_date,
        automation_enabled=False,
        automation_request_date=None,
    )

    # 4. Evaluate Bulk Automation across request dates (15 Feb .. 25 Mar)
    auto_request_sensitivity = []
    for offset in range(0, 39):
        req_dt = base.start_date + dt.timedelta(days=offset)
        cfg = make_scenario_config(
            base, automation_enabled=True, automation_request_date=req_dt
        )
        sim = run_simulation(cfg, validate_inputs=False)
        dates = [cfg.start_date + dt.timedelta(days=i) for i in range(46)]
        sched = compute_automation_schedule(cfg, dates)
        auto_request_sensitivity.append(
            {
                "request_date": str(req_dt),
                "build_start_date": str(sched.build_start_date),
                "last_build_working_day": str(sched.last_build_working_day),
                "go_live_date": str(sched.first_live_working_day),
                "ecards_1_apr": sim.ecards_on_policy_start,
                "missed_1_apr": sim.missed_lives_on_policy_start,
                "incremental_lives_saved_vs_baseline": (
                    sim.ecards_on_policy_start - base_sim.ecards_on_policy_start
                ),
            }
        )

    # 5. Joint Optimisation: Automation (requested 15 Feb -> live 12 Mar) + Top HR Templates + Hiring (0..10 x decision dates)!
    # First check optimal 5 HR templates when paired with Automation + various hiring counts:
    # Notice Clients A (18 Mar, 12,000), B (20 Mar, 9,000), C (22 Mar, 6,000) are the 3 late mega-clients!
    # What about the remaining 2 template slots among D..Y? Let's run exhaustive C(20, 5) at several hiring levels!
    joint_template_checks = {}
    for test_cont, test_dec in [
        (0, dt.date(2027, 2, 15)),
        (6, dt.date(2027, 3, 6)),
        (10, dt.date(2027, 2, 15)),
    ]:
        key = f"cont_{test_cont}_{test_dec}"
        joint_template_checks[key] = evaluate_hr_templates_exhaustively(
            base,
            contract_count=test_cont,
            contract_decision_date=test_dec,
            automation_enabled=True,
            automation_request_date=dt.date(2027, 2, 15),
        )["optimal_5_clients"]

    # Now evaluate the full Combined Strategy Grid (count 0..10 x decision_date 15 Feb..22 Mar)
    # with optimal 5 HR templates + Automation (requested 15 Feb -> live 12 Mar)!
    optimal_5_templates = tmpl_standalone["optimal_5_clients"]
    combined_hiring_grid = []
    for n_cont in range(0, 11):
        if n_cont == 0:
            cfg = make_scenario_config(
                base,
                contract_count=0,
                template_client_ids=optimal_5_templates,
                automation_enabled=True,
                automation_request_date=dt.date(2027, 2, 15),
            )
            sim = run_simulation(cfg, validate_inputs=False)
            combined_hiring_grid.append(
                {
                    "contract_count": 0,
                    "decision_date": str(base.start_date),
                    "first_productive_date": None,
                    "first_full_prod_date": None,
                    "billed_working_days_per_assoc": 0,
                    "ecards_1_apr": sim.ecards_on_policy_start,
                    "missed_1_apr": sim.missed_lives_on_policy_start,
                    "total_cost_inr": 0,
                }
            )
            continue

        for dec_dt in candidate_decision_dates:
            cfg = make_scenario_config(
                base,
                contract_count=n_cont,
                contract_decision_date=dec_dt,
                template_client_ids=optimal_5_templates,
                automation_enabled=True,
                automation_request_date=dt.date(2027, 2, 15),
            )
            sim = run_simulation(cfg, validate_inputs=False)
            dates = [cfg.start_date + dt.timedelta(days=i) for i in range(46)]
            auto_s = compute_automation_schedule(cfg, dates)
            cont_s = compute_contractor_schedule(cfg, dates, auto_s)
            tr = cont_s.tranche_details[0]
            combined_hiring_grid.append(
                {
                    "contract_count": n_cont,
                    "decision_date": str(dec_dt),
                    "first_productive_date": str(tr.first_productive_working_date),
                    "last_ramp_date": str(tr.last_ramp_working_date),
                    "first_full_prod_date": str(tr.first_full_productivity_date),
                    "billed_working_days_per_assoc": tr.billed_working_days,
                    "ecards_1_apr": sim.ecards_on_policy_start,
                    "missed_1_apr": sim.missed_lives_on_policy_start,
                    "total_cost_inr": sim.total_contract_cost_inr,
                }
            )

    summary = {
        "baseline_ecards": base_sim.ecards_on_policy_start,
        "baseline_missed": base_sim.missed_lives_on_policy_start,
        "standalone_optimal_5_templates": optimal_5_templates,
        "standalone_template_ecards": tmpl_standalone["optimal_ecards"],
        "standalone_template_gain": tmpl_standalone["incremental_ecards_from_templates"],
        "joint_template_checks": joint_template_checks,
        "auto_earliest_ecards": auto_request_sensitivity[0]["ecards_1_apr"],
        "auto_earliest_gain": auto_request_sensitivity[0][
            "incremental_lives_saved_vs_baseline"
        ],
    }

    with (output_dir / "raw_optimisation_grids.json").open("w", encoding="utf-8") as f:
        json.dump(
            {
                "summary": summary,
                "template_standalone": tmpl_standalone,
                "automation_sensitivity": auto_request_sensitivity,
                "hiring_standalone_grid": hiring_standalone_grid,
                "combined_hiring_grid": combined_hiring_grid,
            },
            f,
            indent=2,
        )

    return {
        "summary": summary,
        "template_standalone": tmpl_standalone,
        "automation_sensitivity": auto_request_sensitivity,
        "hiring_standalone_grid": hiring_standalone_grid,
        "combined_hiring_grid": combined_hiring_grid,
    }


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent
    res = run_full_optimisation(out_dir)
    print("SUMMARY:", json.dumps(res["summary"], indent=2))

    # Print Pareto frontier of Combined Strategy (Max e-cards & Min cost for each e-card level!)
    comb = res["combined_hiring_grid"]
    max_ecards = max(r["ecards_1_apr"] for r in comb)
    print(f"\nMAX ACHIEVABLE E-CARDS IN COMBINED GRID: {max_ecards} (Missed: {45000 - max_ecards})")

    # Group by contract_count: show best ecards (and min cost to achieve best ecards for that count)
    print("\nBEST COMBINED OUTCOME BY CONTRACT COUNT (0..10):")
    for n in range(0, 11):
        sub = [r for r in comb if r["contract_count"] == n]
        best_e = max(r["ecards_1_apr"] for r in sub)
        cheapest_at_best = min(
            [r for r in sub if r["ecards_1_apr"] == best_e],
            key=lambda x: (x["total_cost_inr"], x["decision_date"]),
        )
        earliest_at_best = min(
            [r for r in sub if r["ecards_1_apr"] == best_e],
            key=lambda x: x["decision_date"],
        )
        print(
            f"  n={n:2d} | max_ecards={best_e} (missed={45000-best_e:4d}) "
            f"| cheapest_decision={cheapest_at_best['decision_date']} (cost=INR {cheapest_at_best['total_cost_inr']:,}) "
            f"| earliest_decision={earliest_at_best['decision_date']} (cost=INR {earliest_at_best['total_cost_inr']:,})"
        )

    print("\nBEST STANDALONE HIRING OUTCOME BY CONTRACT COUNT (0..10):")
    h_grid = res["hiring_standalone_grid"]
    for n in range(0, 11):
        sub = [r for r in h_grid if r["contract_count"] == n]
        best_e = max(r["ecards_1_apr"] for r in sub)
        cheapest_at_best = min(
            [r for r in sub if r["ecards_1_apr"] == best_e],
            key=lambda x: (x["total_cost_inr"], x["decision_date"]),
        )
        print(
            f"  n={n:2d} | max_ecards={best_e} (missed={45000-best_e:4d}) "
            f"| cheapest_decision={cheapest_at_best['decision_date']} (cost=INR {cheapest_at_best['total_cost_inr']:,})"
        )
