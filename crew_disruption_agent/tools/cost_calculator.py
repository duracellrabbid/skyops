"""Tool 5: Calculate cost for reassignment option."""
import math
from typing import Any, Dict


def calculate_cost(
    swaps: list,
    additional_delay_minutes: int,
    pax_count: int,
    original_delay_hours: int,
    option_id: int = 1
) -> Dict[str, Any]:
    """
    Calculates operational cost for a reassignment option.
    
    Cost components:
    - standby_cost: Per crew
    - hotel_cost: SGD 180/person/night
    - transport_cost: SGD 150/person
    - meal_allowance: SGD 30/person (if delay > 4h)
    - passenger_delay_cost: SGD 50/pax (if delay > 3h)
    - additional_delay_cost: SGD 500/hour
    - crew_positioning_cost: SGD 200/person
    
    Args:
        swaps: List of crew swaps {"out": id, "in_crew_id": id, "role": role, "cost": cost}
        additional_delay_minutes: Extra delay beyond original disruption
        pax_count: Number of passengers
        original_delay_hours: Original disruption delay
        option_id: Option number for reporting
    
    Returns:
        Cost breakdown dict with all 7 components
    """
    standby_cost = sum(swap.get("cost", 0) for swap in swaps)
    hotel_cost = 0  # Simplified: assume same-day operations
    transport_cost = len(swaps) * 150  # Simplified
    
    meal_allowance = (len(swaps) * 30) if original_delay_hours > 4 else 0
    passenger_delay_cost = (pax_count * 50) if original_delay_hours > 3 else 0
    additional_delay_cost = math.ceil(additional_delay_minutes / 60) * 500
    crew_positioning_cost = 0  # Simplified
    
    total = (
        standby_cost + hotel_cost + transport_cost +
        meal_allowance + passenger_delay_cost +
        additional_delay_cost + crew_positioning_cost
    )
    
    return {
        "option_id": option_id,
        "standby_cost": standby_cost,
        "hotel_cost": hotel_cost,
        "transport_cost": transport_cost,
        "meal_allowance": meal_allowance,
        "passenger_delay_cost": passenger_delay_cost,
        "additional_delay_cost": additional_delay_cost,
        "crew_positioning_cost": crew_positioning_cost,
        "total_cost": total,
        "currency": "SGD"
    }
