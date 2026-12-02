"""
Final decision run (fast, targeted). Uses the exhaustive-search findings in
raw_optimisation_grids.json / optimiser.py to restrict the search space:
- HR templates: A, B, C appear in every jointly-optimal set when automation is on, so we
  fix A,B,C and search all C(17,2)=136 pairs for the remaining 2 slots, and also evaluate
  the exhaustive standalone winner (W,X,Y,A,B).
- Hiring: 0..10 associates at earliest (15 Feb), cheapest-optimal (6 Mar) and +5 day delay (11 Mar).
Writes final_decisions.json, scenarios.csv, hiring_grid.csv, template_evaluation.csv, plan_b_clients.csv.
"""
from __future__ import annotations

import csv
import datetime as dt
import itertools
import json
from pathlib import Path

from optimiser import make_scenario_config  # noqa: E402  (also sets sys.path)
from nova_engine import (
    compute_automation_schedule,
    compute_contractor_schedule,
    compute_critical_dates,
    compute_plan_b_segmentation,
    load_default_config,
    run_simulation,
    verify_simulation_invariants,
)

OUT = Path(__file__).resolve().parent
D = dt.date
AUTO_REQ = D(2027, 2, 15)
HIRE_DATE = D(2027, 3, 6)
DELAY_DATE = HIRE_DATE + dt.timedelta(days=5)


def sim(base, **kw):
    s = run_simulation(make_scenario_config(base, **kw), validate_inputs=False)
    assert all(verify_simulation_invariants(s).values())
    return s


def main():
    base = load_default_config()
    base_sim = run_simulation(base, strict_baseline_portfolio=True)
    B = base_sim.ecards_on_policy_start

    # ---- HR template selection (jointly with automation + 5 contractors @ 6 Mar) ----
    eligible = [c.client_id for c in base.clients
                if (c.arrival_date - base.start_date).days >= base.hr_template_min_lead_days]
    others = [x for x in eligible if x not in ("A", "B", "C")]
    cands = [("A", "B", "C") + p for p in itertools.combinations(others, 2)] + [("W", "X", "Y", "A", "B")]
    ctx = dict(contract_count=5, contract_decision_date=HIRE_DATE,
               automation_enabled=True, automation_request_date=AUTO_REQ)
    best = max(cands, key=lambda t: (sim(base, template_client_ids=t, **ctx).ecards_on_policy_start,
                                      -sum(ord(x) for x in t)))
    TPL = list(best)

    # ---- Hiring grid (with automation + templates) & standalone ----
    hiring_rows = []
    for n in range(11):
        row = {"contract_count": n}
        for label, ddt in (("earliest_15Feb", base.start_date), ("recommended_6Mar", HIRE_DATE), ("delayed_11Mar", DELAY_DATE)):
            s = sim(base, contract_count=n, contract_decision_date=ddt, template_client_ids=TPL,
                    automation_enabled=True, automation_request_date=AUTO_REQ)
            row[f"{label}_ecards"] = s.ecards_on_policy_start
            row[f"{label}_cost_inr"] = s.total_contract_cost_inr
        s_alone = sim(base, contract_count=n, contract_decision_date=HIRE_DATE)
        row["hiring_only_6Mar_ecards"] = s_alone.ecards_on_policy_start
        hiring_rows.append(row)
    for i, r in enumerate(hiring_rows):
        prev = hiring_rows[i - 1]["recommended_6Mar_ecards"] if i else r["recommended_6Mar_ecards"]
        r["marginal_lives_vs_n_minus_1"] = r["recommended_6Mar_ecards"] - prev
        dcost = r["recommended_6Mar_cost_inr"] - (hiring_rows[i - 1]["recommended_6Mar_cost_inr"] if i else 0)
        dl = r["marginal_lives_vs_n_minus_1"]
        r["marginal_cost_per_life_inr"] = round(dcost / dl) if i and dl > 0 else None

    # Decision rule (documented policy, not a source fact): add associates while each extra
    # associate saves >= 100 lives (i.e. marginal cost <= INR 324/life). Stop at the knee.
    N = 0
    for r in hiring_rows[1:]:
        if r["marginal_lives_vs_n_minus_1"] >= 100:
            N = r["contract_count"]
        else:
            break

    # ---- 8 canonical scenarios (all use identical engine) ----
    scen_defs = {
        "1 Baseline": {},
        "2 Hiring only": dict(contract_count=N, contract_decision_date=HIRE_DATE),
        "3 HR template only": dict(template_client_ids=TPL),
        "4 Automation only": dict(automation_enabled=True, automation_request_date=AUTO_REQ),
        "5 Hiring + HR template": dict(contract_count=N, contract_decision_date=HIRE_DATE, template_client_ids=TPL),
        "6 Hiring + automation": dict(contract_count=N, contract_decision_date=HIRE_DATE, automation_enabled=True, automation_request_date=AUTO_REQ),
        "7 HR template + automation": dict(template_client_ids=TPL, automation_enabled=True, automation_request_date=AUTO_REQ),
        "8 Combined strategy": dict(contract_count=N, contract_decision_date=HIRE_DATE, template_client_ids=TPL, automation_enabled=True, automation_request_date=AUTO_REQ),
        "8b Combined, hiring decided 5 days late (11 Mar)": dict(contract_count=N, contract_decision_date=DELAY_DATE, template_client_ids=TPL, automation_enabled=True, automation_request_date=AUTO_REQ),
    }
    scen_rows, sims = [], {}
    for name, kw in scen_defs.items():
        s = sim(base, **kw)
        sims[name] = s
        scen_rows.append({"scenario": name, "ecards_1_apr": s.ecards_on_policy_start,
                          "missed_1_apr": s.missed_lives_on_policy_start,
                          "coverage_pct": round(100 * s.coverage_pct_on_policy_start, 2),
                          "lives_saved_vs_baseline": s.ecards_on_policy_start - B,
                          "contract_cost_inr": s.total_contract_cost_inr})

    comb = sims["8 Combined strategy"]
    cfg = make_scenario_config(base, **scen_defs["8 Combined strategy"])
    dates = [cfg.start_date + dt.timedelta(days=i) for i in range(46)]
    au = compute_automation_schedule(cfg, dates)
    co = compute_contractor_schedule(cfg, dates, au)
    tr = co.tranche_details[0] if co.tranche_details else None

    # ---- Template evaluation table (all 25 clients) ----
    tpl_rows = []
    no_tpl = sim(base, **{k: v for k, v in scen_defs["6 Hiring + automation"].items()}).ecards_on_policy_start
    for c in base.clients:
        lead = (c.arrival_date - base.start_date).days
        elig = lead >= base.hr_template_min_lead_days
        e15, e6 = round(c.lives * 0.15), round(c.lives * 0.06)
        single = (sim(base, template_client_ids=[c.client_id], **{k: v for k, v in scen_defs["6 Hiring + automation"].items()}).ecards_on_policy_start - no_tpl) if elig else 0
        tpl_rows.append({"client": c.client_id, "lives": c.lives, "arrival": str(c.arrival_date), "insurer": c.insurer,
                         "eligible_if_sent_15Feb": elig,
                         "latest_dispatch_date": str(c.arrival_date - dt.timedelta(days=7)) if elig else "INELIGIBLE (<7 days from 15 Feb)",
                         "errors_at_15pct": e15, "errors_at_6pct": e6 if elig else e15,
                         "errors_avoided": (e15 - e6) if elig else 0,
                         "standalone_marginal_lives_in_plan": single, "selected": c.client_id in TPL})

    crit_base = compute_critical_dates(base_sim)
    pb = compute_plan_b_segmentation(comb)
    pb_base = compute_plan_b_segmentation(base_sim)

    def pbd(p):
        return {"total_missed": p.total_missed_lives, "awaiting_validation": p.awaiting_validation,
                "awaiting_hr_correction": p.awaiting_hr_correction,
                "awaiting_insurer_endorsement": p.awaiting_insurer_endorsement,
                "awaiting_ecard_generation": p.awaiting_ecard_generation,
                "insurer_rejected_in_hr_loop": p.insurer_rejected_in_hr_loop,
                "clients": [vars(r) | {"arrival_date": str(r.arrival_date)} for r in p.affected_clients]}

    # Bottleneck evidence: daily validation capacity vs arrivals 18-27 Mar
    late = [r for r in base_sim.daily_rows if D(2027, 3, 18) <= r.date <= D(2027, 3, 27)]
    out = {
        "baseline": {"ecards": B, "missed": base_sim.missed_lives_on_policy_start,
                     "coverage_pct": round(100 * base_sim.coverage_pct_on_policy_start, 2),
                     "late_window_capacity_18_27Mar": sum(r.total_validation_capacity for r in late),
                     "late_window_arrivals_A_B_C": 27000, "plan_b": pbd(pb_base)},
        "critical_dates": {k: {"theoretical": str(getattr(crit_base, k).theoretical_zero_queue_last_safe_date),
                               "operational_baseline": str(getattr(crit_base, k).operational_first_record_last_safe_date)}
                           for k in ("clean_record_arrival", "caught_error_arrival", "missed_error_arrival", "corrected_hr_return")}
                          | {"last_safe_upload": str(crit_base.effective_working_last_upload_date)},
        "decision_1_hiring": {"count": N, "decision_date": str(HIRE_DATE),
                              "first_productive": str(tr.first_productive_working_date) if tr else None,
                              "ramp_end": str(tr.last_ramp_working_date) if tr else None,
                              "full_productivity": str(tr.first_full_productivity_date) if tr else None,
                              "billed_days_per_associate": tr.billed_working_days if tr else 0,
                              "total_cost_inr": comb.total_contract_cost_inr,
                              "daily_capacity_ramp_pre_auto": N * 150, "daily_capacity_full_post_auto": N * 450,
                              "lives_saved_vs_plan_without_hiring": comb.ecards_on_policy_start - sims["7 HR template + automation"].ecards_on_policy_start,
                              "delay_5_days": {"decision_date": str(DELAY_DATE),
                                               "ecards": sims["8b Combined, hiring decided 5 days late (11 Mar)"].ecards_on_policy_start,
                                               "cost_inr": sims["8b Combined, hiring decided 5 days late (11 Mar)"].total_contract_cost_inr},
                              "rule": "add associates while each extra associate saves >= 100 lives"},
        "decision_2_templates": {"clients": TPL, "dispatch_date": str(base.start_date),
                                 "lives_saved_vs_plan_without_templates": comb.ecards_on_policy_start - sims["6 Hiring + automation"].ecards_on_policy_start,
                                 "errors_avoided": sum(r["errors_avoided"] for r in tpl_rows if r["selected"])},
        "decision_3_automation": {"request_date": str(AUTO_REQ), "build_start": str(au.build_start_date),
                                  "last_build_day": str(au.last_build_working_day), "go_live": str(au.first_live_working_day),
                                  "lives_saved_vs_plan_without_automation": comb.ecards_on_policy_start - sims["5 Hiring + HR template"].ecards_on_policy_start,
                                  "perm_capacity_increase_per_day": 6 * 150},
        "combined": {"ecards": comb.ecards_on_policy_start, "missed": comb.missed_lives_on_policy_start,
                     "coverage_pct": round(100 * comb.coverage_pct_on_policy_start, 2), "plan_b": pbd(pb)},
        "max_ecards_with_10_hires": max(r["earliest_15Feb_ecards"] for r in hiring_rows),
    }
    (OUT / "final_decisions.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for fn, rows in (("scenarios.csv", scen_rows), ("hiring_grid.csv", hiring_rows), ("template_evaluation.csv", tpl_rows),
                     ("plan_b_clients_combined.csv", out["combined"]["plan_b"]["clients"])):
        if rows:
            with (OUT / fn).open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
    comb.to_daily_dataframe().to_csv(OUT / "combined_daily_metrics.csv", index=False)
    print(json.dumps({k: v for k, v in out.items() if k not in ("baseline",)} | {"baseline": {k: v for k, v in out["baseline"].items() if k != "plan_b"}}, indent=1, default=str)[:6000])
    for r in scen_rows:
        print(r)
    for r in hiring_rows:
        print(r)


if __name__ == "__main__":
    main()
