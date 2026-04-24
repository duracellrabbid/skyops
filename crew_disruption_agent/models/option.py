"""Reassignment option and cost models."""
from pydantic import BaseModel
from typing import List, Dict, Any


class CrewSwap(BaseModel):
    """One crew replacement."""
    out: str  # Crew ID being removed
    in_crew_id: str  # Crew ID being added
    role: str


class CostBreakdown(BaseModel):
    """Tool 5 output: Cost components."""
    option_id: int
    standby_cost: int
    hotel_cost: int
    transport_cost: int
    meal_allowance: int
    passenger_delay_cost: int
    additional_delay_cost: int
    crew_positioning_cost: int
    total_cost: int
    currency: str  # SGD


class ReassignmentOption(BaseModel):
    """Tool 6 output: One solution option."""
    option_id: int
    label: str
    swaps: List[CrewSwap]
    retained_crew: List[str]
    additional_delay_minutes: int
    compliance_status: str
    cost: Dict[str, Any]
