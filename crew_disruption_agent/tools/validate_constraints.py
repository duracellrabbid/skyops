"""Tool 4: Validate crew constraints."""
from typing import List, Dict, Any

from ..utils.time_utils import time_to_minutes
from ..utils.constants import MIN_REST_HOURS


def validate_constraints(
    crew: List[Dict[str, Any]],
    flight: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Checks every assigned crew member against regulatory hard rules.
    
    Rules (in order):
    1. Max duty time: new_departure + flight_duration > max_duty_end → VIOLATION
    2. Min rest: Hours since last_rest < 10h at departure → VIOLATION
    3. Role match (assumed all match for now)
    4. Aircraft qualification
    5. Visa for destination
    6. Current location matches origin
    
    Args:
        crew: List of assigned crew members
        flight: Flight info dict
    
    Returns:
        List of eligibility results with violations and risk_level
    """
    results = []
    new_dep_min = time_to_minutes(flight["new_departure"])
    flight_duration = flight["flight_duration_minutes"]
    # Use country code for visa check (destination_country), fall back to destination
    destination = flight.get("destination_country", flight["destination"])
    origin = flight["origin"]
    
    for c in crew:
        violations = []
        
        # Rule 1: Max duty time
        arrival_min = new_dep_min + flight_duration
        max_duty_min = time_to_minutes(c["max_duty_end"])
        duty_buffer = max_duty_min - arrival_min
        
        if arrival_min > max_duty_min:
            over_by_hours = (arrival_min - max_duty_min) // 60
            over_by_mins = (arrival_min - max_duty_min) % 60
            violations.append(
                f"Exceeds max duty time by {over_by_hours}h {over_by_mins}m"
            )
        
        # Rule 2: Min rest since last duty
        last_rest_min = time_to_minutes(c["last_rest_end"])
        rest_hours = (new_dep_min - last_rest_min) / 60
        if rest_hours < MIN_REST_HOURS:
            violations.append(f"Insufficient rest: {rest_hours:.1f}h < {MIN_REST_HOURS}h")
        
        # Rule 4: Aircraft qualification
        if flight["aircraft"] not in c["qualified_aircraft"]:
            violations.append(f"Not qualified for {flight['aircraft']}")
        
        # Rule 5: Visa
        if destination not in c["visa"]:
            violations.append(f"No visa for destination {destination}")
        
        # Rule 6: Location
        if c["current_location"] != origin:
            violations.append(f"Not at departure airport {origin}")
        
        # Determine risk level
        if violations:
            if duty_buffer < 0:
                risk_level = "HIGH"
            elif duty_buffer < 30:
                risk_level = "MEDIUM"
            else:
                risk_level = "HIGH"  # Has violations
        else:
            if duty_buffer < 30:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
        
        results.append({
            "crew_id": c["crew_id"],
            "name": c["name"],
            "role": c["role"],
            "eligible": len(violations) == 0,
            "violations": violations,
            "risk_level": risk_level,
            "duty_buffer_minutes": duty_buffer
        })
    
    return results
