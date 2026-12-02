"""
Plan B Exception Segmentation (Section 10).
Decomposes all lives missing an active e-card on 1 April into the 5 required
mutually exclusive operational buckets, both portfolio-wide and client-by-client.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .schemas import SimulationResult


@dataclass
class ClientPlanBRow:
    client_id: str
    client_name: str
    insurer: str
    arrival_date: dt.date
    total_lives: int
    ecards_active_on_deadline: int
    total_missed_lives: int
    awaiting_hr_correction: int
    awaiting_validation: int
    awaiting_insurer_endorsement: int
    awaiting_ecard_generation: int
    insurer_rejected_in_hr_loop: int
    not_yet_arrived: int


@dataclass
class PlanBReport:
    deadline_date: dt.date
    total_portfolio_lives: int
    total_active_ecards: int
    total_missed_lives: int
    awaiting_hr_correction: int
    awaiting_validation: int
    awaiting_insurer_endorsement: int
    awaiting_ecard_generation: int
    insurer_rejected_in_hr_loop: int
    not_yet_arrived: int
    affected_clients: list[ClientPlanBRow]


def compute_plan_b_segmentation(sim: SimulationResult) -> PlanBReport:
    """
    Produces an exact, reconciled segmentation of all lives without an e-card on
    `policy_start_date` (1 April 2027).
    """
    affected_rows: list[ClientPlanBRow] = []

    tot_hr_caught = 0
    tot_val = 0
    tot_endorse = 0
    tot_ecard = 0
    tot_rejected = 0
    tot_not_arrived = 0

    for c in sim.client_outcomes:
        tot_hr_caught += c.awaiting_hr_correction
        tot_val += c.awaiting_validation
        tot_endorse += c.awaiting_insurer_endorsement
        tot_ecard += c.awaiting_ecard_generation
        tot_rejected += c.insurer_rejected_in_hr_loop
        tot_not_arrived += c.not_yet_arrived

        if c.missed_deadline_lives > 0:
            affected_rows.append(
                ClientPlanBRow(
                    client_id=c.client_id,
                    client_name=c.client_name,
                    insurer=c.insurer,
                    arrival_date=c.arrival_date,
                    total_lives=c.lives,
                    ecards_active_on_deadline=c.ecards_by_deadline,
                    total_missed_lives=c.missed_deadline_lives,
                    awaiting_hr_correction=c.awaiting_hr_correction,
                    awaiting_validation=c.awaiting_validation,
                    awaiting_insurer_endorsement=c.awaiting_insurer_endorsement,
                    awaiting_ecard_generation=c.awaiting_ecard_generation,
                    insurer_rejected_in_hr_loop=c.insurer_rejected_in_hr_loop,
                    not_yet_arrived=c.not_yet_arrived,
                )
            )

    reconciled_missed = (
        tot_hr_caught
        + tot_val
        + tot_endorse
        + tot_ecard
        + tot_rejected
        + tot_not_arrived
    )
    assert reconciled_missed == sim.missed_lives_on_policy_start, (
        f"Plan B reconciliation mismatch: {reconciled_missed} != {sim.missed_lives_on_policy_start}"
    )

    return PlanBReport(
        deadline_date=sim.config.policy_start_date,
        total_portfolio_lives=sim.total_portfolio_lives,
        total_active_ecards=sim.ecards_on_policy_start,
        total_missed_lives=sim.missed_lives_on_policy_start,
        awaiting_hr_correction=tot_hr_caught,
        awaiting_validation=tot_val,
        awaiting_insurer_endorsement=tot_endorse,
        awaiting_ecard_generation=tot_ecard,
        insurer_rejected_in_hr_loop=tot_rejected,
        not_yet_arrived=tot_not_arrived,
        affected_clients=affected_rows,
    )
