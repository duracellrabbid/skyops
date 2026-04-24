"""Tool 6: Generate reassignment options."""
from typing import List, Dict, Any


def generate_reassignment_options(
    violations: List[Dict[str, Any]],
    standbys: Dict[str, List[Dict[str, Any]]],
    pax_count: int,
    original_delay_hours: int
) -> List[Dict[str, Any]]:
    """
    Generates up to 4 reassignment options based on violation severity.

    Accepts slimmed inputs to minimise token usage:
      violations  — each item needs only: crew_id, role, risk_level, duty_buffer_minutes
      standbys    — each item needs only: crew_id, cost  (keyed by role)

    Option 1: Targeted Swap  — replace HIGH risk crew only
    Option 2: Expanded Swap  — replace HIGH + MEDIUM risk crew
    Option 3: Full Replacement — replace all crew
    Option 4: Further Delay  — add delay until crew become legal (≤2 h deficit)

    Returns a compact list; cost breakdown is a single total_cost_sgd integer.
    Call calculate_cost separately if you need the full 7-component breakdown.
    """
    from .cost_calculator import calculate_cost

    high_risk = [v for v in violations if v["risk_level"] == "HIGH"]
    medium_risk = [v for v in violations if v["risk_level"] == "MEDIUM"]

    def _make_swaps(crew_list: List[Dict]) -> List[Dict]:
        swaps = []
        # Track which standby index to use per role so we don't double-assign
        role_idx: Dict[str, int] = {}
        for member in crew_list:
            role = member["role"]
            pool = standbys.get(role, [])
            idx = role_idx.get(role, 0)
            if idx < len(pool):
                sb = pool[idx]
                swaps.append({
                    "out": member["crew_id"],
                    "in": sb["crew_id"],
                    "role": role,
                    "cost": sb.get("cost", 0),
                })
                role_idx[role] = idx + 1
        return swaps

    def _total(swaps, extra_delay_min=0, delay_hrs=None):
        breakdown = calculate_cost(
            swaps,
            additional_delay_minutes=extra_delay_min,
            pax_count=pax_count,
            original_delay_hours=delay_hrs if delay_hrs is not None else original_delay_hours,
        )
        return breakdown["total_cost"]

    options = []

    # Option 1 — HIGH risk only
    if high_risk:
        swaps = _make_swaps(high_risk)
        if swaps:
            options.append({
                "option_id": 1,
                "label": "Targeted Swap (HIGH risk only)",
                "swaps_count": len(swaps),
                "swaps": swaps,
                "additional_delay_min": 0,
                "total_cost_sgd": _total(swaps),
            })

    # Option 2 — HIGH + MEDIUM
    risk_crew = high_risk + medium_risk
    if medium_risk:  # only if there's something extra vs option 1
        swaps = _make_swaps(risk_crew)
        if swaps:
            options.append({
                "option_id": 2,
                "label": "Expanded Swap (HIGH + MEDIUM risk)",
                "swaps_count": len(swaps),
                "swaps": swaps,
                "additional_delay_min": 0,
                "total_cost_sgd": _total(swaps),
            })

    # Option 3 — Full replacement
    swaps = _make_swaps(violations)
    if swaps:
        options.append({
            "option_id": 3,
            "label": "Full Crew Replacement",
            "swaps_count": len(swaps),
            "swaps": swaps,
            "additional_delay_min": 0,
            "total_cost_sgd": _total(swaps),
        })

    # Option 4 — Further delay (only if deficit ≤ 120 min)
    deficits = [v["duty_buffer_minutes"] for v in high_risk if v.get("duty_buffer_minutes", 0) < 0]
    if deficits:
        worst = min(deficits)
        if worst >= -120:
            extra = abs(worst) + 30
            options.append({
                "option_id": 4,
                "label": "Further Delay (no crew change)",
                "swaps_count": 0,
                "swaps": [],
                "additional_delay_min": extra,
                "total_cost_sgd": _total([], extra_delay_min=extra,
                                         delay_hrs=original_delay_hours + extra / 60),
            })

    return options
