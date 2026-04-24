"""Crew member and eligibility models."""
from pydantic import BaseModel
from typing import List


class CrewMember(BaseModel):
    """Assigned crew member."""
    crew_id: str
    name: str
    role: str  # Captain, First Officer, Cabin Crew
    duty_start: str
    max_duty_end: str
    last_rest_end: str
    qualified_aircraft: List[str]
    base: str  # SIN, KUL, etc.
    current_location: str
    visa: List[str]  # ISO codes: TH, MY, ID


class EligibilityResult(BaseModel):
    """Tool 4 output: Crew compliance check."""
    crew_id: str
    name: str
    role: str
    eligible: bool
    violations: List[str]
    risk_level: str  # HIGH, MEDIUM, LOW
    duty_buffer_minutes: int


class StandbyCrew(BaseModel):
    """Tool 3 output: Available standby crew."""
    crew_id: str
    name: str
    role: str
    available_from: str  # HH:MM
    qualified_aircraft: List[str]
    base: str
    current_location: str
    visa: List[str]
    cost: int  # SGD
    standby_type: str  # AIRPORT_STANDBY, HOME_STANDBY
