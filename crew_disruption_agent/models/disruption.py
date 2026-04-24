"""Disruption and flight data models."""
from pydantic import BaseModel
from typing import Optional


class DisruptionEvent(BaseModel):
    """Input: User reports a disruption."""
    flight_no: str
    delay_hours: int
    disruption_type: str  # "delay", "cancellation", "crew_illness"


class FlightInfo(BaseModel):
    """Tool 1 output: Flight details."""
    flight_no: str
    route: str
    origin: str
    destination: str
    original_departure: str  # HH:MM
    new_departure: str  # HH:MM
    original_arrival: str
    new_arrival: str
    flight_duration_minutes: int
    aircraft: str  # B787, B777, A350, A320
    pax_count: int
