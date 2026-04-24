"""Tool 2: Get crew roster."""
import json
from pathlib import Path
from typing import List, Dict, Any


def get_crew_roster(flight_no: str) -> List[Dict[str, Any]]:
    """
    Returns the full list of crew currently assigned to the flight.
    
    Args:
        flight_no: Flight number (e.g., "SQ123")
    
    Returns:
        List of crew member dicts
    
    Raises:
        ValueError: If no roster found for flight
    """
    data_path = Path(__file__).parent.parent / "data" / "rosters.json"
    
    with open(data_path) as f:
        rosters = json.load(f)
    
    roster = rosters.get(flight_no, [])
    if not roster:
        raise ValueError(f"No roster found for flight {flight_no}")
    
    return roster
