"""Tool 1: Get flight information."""
import json
from pathlib import Path
from typing import Dict, Any


def get_flight_info(flight_no: str) -> Dict[str, Any]:
    """
    Fetches scheduled and revised flight details for a given disruption.
    
    Args:
        flight_no: Flight number (e.g., "SQ123")
    
    Returns:
        Flight details dict with times, aircraft, pax count
    
    Raises:
        ValueError: If flight not found
    """
    data_path = Path(__file__).parent.parent / "data" / "flights.json"
    
    with open(data_path) as f:
        flights = json.load(f)
    
    flight = next((f for f in flights if f["flight_no"] == flight_no), None)
    if not flight:
        raise ValueError(f"Flight {flight_no} not found")
    
    return flight
