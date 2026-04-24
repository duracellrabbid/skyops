"""Tool 3: Get available standby crew."""
import json
from pathlib import Path
from typing import List, Dict, Any

from ..utils.time_utils import time_to_minutes


def get_available_crew(
    role: str,
    aircraft: str,
    available_by: str,
    destination: str = "BKK"
) -> List[Dict[str, Any]]:
    """
    Finds standby crew who are qualified, rested, and available in time for departure.
    
    Args:
        role: Captain, First Officer, Cabin Crew
        aircraft: B787, B777, A350, A320
        available_by: Departure time (HH:MM)
        destination: Flight destination for visa check (default: BKK)
    
    Returns:
        Top 3 qualified standby crew, sorted by available_from then cost
    
    Filtering logic:
    1. Role must match exactly
    2. Aircraft qualification must include flight aircraft
    3. Available with 30 min reporting buffer before departure
    4. Must have valid visa for destination
    5. Must be at departure airport (SIN)
    6. Sort by available_from, then cost
    """
    data_path = Path(__file__).parent.parent / "data" / "standby_crew.json"
    
    with open(data_path) as f:
        standby = json.load(f)
    
    available_by_minutes = time_to_minutes(available_by)
    buffer_minutes = available_by_minutes - 30
    
    candidates = []
    for c in standby:
        # Filter: role match
        if c["role"] != role:
            continue
        
        # Filter: aircraft qualification
        if aircraft not in c["qualified_aircraft"]:
            continue
        
        # Filter: available with reporting buffer
        if time_to_minutes(c["available_from"]) > buffer_minutes:
            continue
        
        # Filter: visa for destination
        if destination not in c["visa"]:
            continue
        
        # Filter: at departure airport
        if c["current_location"] != "SIN":
            continue
        
        candidates.append(c)
    
    # Sort by availability, then cost
    candidates.sort(key=lambda x: (time_to_minutes(x["available_from"]), x["cost"]))
    
    # Return top 3
    return candidates[:3]
