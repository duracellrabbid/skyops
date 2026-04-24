"""Integration tests for the crew disruption agent."""
import pytest
from agent import root_agent
from tools.flight_info import get_flight_info
from tools.crew_roster import get_crew_roster
from tools.validate_constraints import validate_constraints
from tools.crew_available import get_available_crew
from tools.cost_calculator import calculate_cost
from tools.reassignment_gen import generate_reassignment_options


class TestIntegration:
    """Integration tests for full disruption analysis pipeline."""

    def test_full_analysis_pipeline_sq123(self):
        """Test complete analysis for SQ123 disruption."""
        # Step 1: Get flight info
        flight = get_flight_info("SQ123")
        assert flight["flight_no"] == "SQ123"
        
        # Step 2: Get crew roster
        crew = get_crew_roster("SQ123")
        assert len(crew) > 0
        
        # Step 3: Validate constraints
        violations = validate_constraints(crew, flight)
        assert all("risk_level" in v for v in violations)
        
        # Step 4: Get standby crew for each role
        roles = set(c["role"] for c in crew)
        standbys = {}
        for role in roles:
            standbys[role] = get_available_crew(role, flight["aircraft"], flight["new_departure"])
        
        # Step 5: Generate options
        options = generate_reassignment_options(
            violations,
            standbys,
            flight,
            flight["pax_count"],
            3
        )
        
        # Verify we got options
        assert len(options) > 0
        
        # Verify option structure
        for option in options:
            assert option["option_id"] in [1, 2, 3, 4]
            assert option["compliance_status"] in ["FULLY_COMPLIANT", "INFEASIBLE"]
            assert "cost" in option
            assert option["cost"]["currency"] == "SGD"

    def test_different_flight_sq234(self):
        """Test analysis for different flight SQ234."""
        flight = get_flight_info("SQ234")
        crew = get_crew_roster("SQ234")
        violations = validate_constraints(crew, flight)
        
        # Should have eligibility results for all crew
        assert len(violations) == len(crew)

    def test_cost_tracking_across_options(self):
        """Test that cost tracking is accurate across all options."""
        flight = get_flight_info("SQ123")
        crew = get_crew_roster("SQ123")
        violations = validate_constraints(crew, flight)
        
        standbys = {
            "Captain": get_available_crew("Captain", flight["aircraft"], flight["new_departure"]),
            "First Officer": get_available_crew("First Officer", flight["aircraft"], flight["new_departure"]),
            "Cabin Crew": get_available_crew("Cabin Crew", flight["aircraft"], flight["new_departure"]),
        }
        
        options = generate_reassignment_options(violations, standbys, flight, flight["pax_count"], 3)
        
        # All options should have cost information
        for option in options:
            cost = option["cost"]
            assert cost["total_cost"] >= 0
            assert cost["total_cost"] == (
                cost["standby_cost"] + cost["hotel_cost"] +
                cost["transport_cost"] + cost["meal_allowance"] +
                cost["passenger_delay_cost"] + cost["additional_delay_cost"] +
                cost["crew_positioning_cost"]
            )


def test_agent_initialization():
    """Test that root agent initializes correctly."""
    assert root_agent is not None
    assert root_agent.name == "crew_disruption_agent"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
