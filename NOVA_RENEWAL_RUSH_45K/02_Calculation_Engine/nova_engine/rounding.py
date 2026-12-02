"""
Deterministic integer rounding and Two-Stage QUOTIENT slice allocation.
Matches standard Excel ROUND(..., 0) and QUOTIENT(...) to the exact integer
with zero lost/created lives and zero negative daily increments.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache


def excel_round(value: float | int | Decimal) -> int:
    """
    Matches Excel ROUND(value, 0) (round half away from zero) using exact Decimal arithmetic
    on 15 significant digits (Excel's internal precision), preventing binary float drift.
    """
    if isinstance(value, int):
        return value
    if isinstance(value, Decimal):
        d = value
    else:
        d = Decimal(f"{value:.15g}")
    return int(d.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@lru_cache(maxsize=4096)
def allocate_batch_cohorts(
    lives: int, error_rate: float, detection_rate: float
) -> tuple[int, int, int, int]:
    """
    Splits a batch of `lives` into exact integers:
        (clean_records, caught_errors, missed_errors, total_errors)
    such that clean_records + caught_errors + missed_errors == lives.

    Matches Excel formulas:
        Total_Errors  = ROUND(Lives * Error_Rate, 0)
        Caught_Errors = ROUND(Total_Errors * Detection_Rate, 0)
        Missed_Errors = Total_Errors - Caught_Errors
        Clean_Records = Lives - Total_Errors
    """
    if lives < 0:
        raise ValueError(f"lives cannot be negative, got {lives}")
    if lives == 0:
        return 0, 0, 0, 0

    d_lives = Decimal(lives)
    d_err = Decimal(f"{error_rate:.15g}")
    d_det = Decimal(f"{detection_rate:.15g}")

    total_errors = excel_round(d_lives * d_err)
    total_errors = max(0, min(lives, total_errors))

    caught_errors = excel_round(Decimal(total_errors) * d_det)
    caught_errors = max(0, min(total_errors, caught_errors))

    missed_errors = total_errors - caught_errors
    clean_records = lives - total_errors

    assert clean_records >= 0 and caught_errors >= 0 and missed_errors >= 0
    assert clean_records + caught_errors + missed_errors == lives
    return clean_records, caught_errors, missed_errors, total_errors


def cumulative_quotient_split(
    u_prev: int,
    u_curr: int,
    batch_lives: int,
    batch_total_errors: int,
    batch_caught_errors: int,
) -> tuple[int, int, int]:
    """
    Computes exact integer (delta_clean, delta_caught, delta_missed) when cumulative
    validated progress through a batch of `batch_lives` advances from `u_prev` to `u_curr`
    (0 <= u_prev <= u_curr <= batch_lives).

    Matches Excel Two-Stage QUOTIENT formulas:
        E_cum(u) = IF(N=0, 0, QUOTIENT(2 * E * u + N, 2 * N))
        K_cum(u) = IF(E=0, 0, QUOTIENT(2 * K * E_cum(u) + E, 2 * E))
    """
    if not (0 <= u_prev <= u_curr <= batch_lives):
        raise ValueError(
            f"Invalid cumulative slice bounds: u_prev={u_prev}, u_curr={u_curr}, batch_lives={batch_lives}"
        )
    if batch_lives == 0 or u_curr == u_prev:
        return 0, 0, 0

    e_prev = (2 * batch_total_errors * u_prev + batch_lives) // (2 * batch_lives)
    e_curr = (2 * batch_total_errors * u_curr + batch_lives) // (2 * batch_lives)

    if batch_total_errors > 0:
        k_prev = (2 * batch_caught_errors * e_prev + batch_total_errors) // (
            2 * batch_total_errors
        )
        k_curr = (2 * batch_caught_errors * e_curr + batch_total_errors) // (
            2 * batch_total_errors
        )
    else:
        k_prev = 0
        k_curr = 0

    delta_u = u_curr - u_prev
    delta_e = e_curr - e_prev
    delta_caught = k_curr - k_prev
    delta_missed = delta_e - delta_caught
    delta_clean = delta_u - delta_e

    assert delta_clean >= 0 and delta_caught >= 0 and delta_missed >= 0
    assert delta_clean + delta_caught + delta_missed == delta_u
    return delta_clean, delta_caught, delta_missed
