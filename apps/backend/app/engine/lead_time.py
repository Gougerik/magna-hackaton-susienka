"""Replenishment lead time (mandatory calculation 2). Pure functions, seconds and pieces."""

from app.domain.models import ScenarioParams


def amr_travel_s(params: ScenarioParams) -> float:
    """One-way AMR drive Existing SM → Line-2 SM (200 m at 4 km/h = 180 s)."""
    return params.amr_distance_m / params.amr_speed_mps


def amr_cycle_s(params: ScenarioParams) -> float:
    """Full AMR loop: load, drive, unload, drive back with empties (≈ 420 s) plus delay."""
    return (
        params.amr_load_s
        + 2 * amr_travel_s(params)
        + params.amr_unload_s
        + params.amr_delay_s
    )


def amr_lead_time_s(params: ScenarioParams) -> float:
    """Time from request creation until material is in the Line-2 SM.

    Delivery itself takes load + drive + unload (≈ 240 s), but a request usually waits for an
    AMR that is still on its way back, so the lead time is one full loop (D17, golden values
    MAG-20 use 420 s). The AMR delay scenario lengthens it via `amr_delay_s`.
    """
    return amr_cycle_s(params)


def tier2_hop_s(params: ScenarioParams) -> float:
    """Short hop Line-2 SM → point of use (default 0 m: SM at the line, mentors), separate from the AMR loop."""
    return params.tier2_distance_m / params.amr_speed_mps


def tier2_delivery_s(params: ScenarioParams) -> float:
    """Line-2 SM → point of use: load, tier-2 hop, unload (no AMR-loop delay)."""
    return params.amr_load_s + tier2_hop_s(params) + params.amr_unload_s


def consumption_during_lt(demand_per_h: float, lead_time_s: float) -> float:
    """Pieces consumed while a replenishment is under way."""
    return demand_per_h * lead_time_s / 3600
