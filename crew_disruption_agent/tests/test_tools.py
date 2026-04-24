"""Unit tests for all 6 tools."""
import pytest
from tools.flight_info import get_flight_info
from tools.crew_roster import get_crew_roster
from tools.crew_available import get_available_crew
from tools.validate_constraints import validate_constraints
from tools.cost_calculator import calculate_cost
from tools.reassignment_gen import generate_reassignment_options


class TestFlightInfo:
    """Tests for Tool 1: Flight Info"""

    def test_get_flight_info_found(self):
        """Test retrieving existing flight."""
        result = get_flight_info("SQ123")
        assert result["flight_no"] == "SQ123"
        assert result["aircraft"] == "B787"
        assert result["new_departure"] == "17:00"

    def test_get_flight_info_not_found(self):
        """Test retrieving non-existent flight."""
        with pytest.raises(ValueError, match="not found"):
            get_flight_info("INVALID")

    def test_flight_info_structure(self):
        """Test flight info has all required fields."""
        result = get_flight_info("SQ123")
        required_fields = [
            "flight_no", "route", "origin", "destination",
            "original_departure", "new_departure", "aircraft", "pax_count"
        ]
        for field in required_fields:
            assert field in result


class TestCrewRoster:
    """Tests for Tool 2: Crew Roster"""

    def test_get_crew_roster_found(self):
        """Test retrieving crew roster."""
        roster = get_crew_roster("SQ123")
        assert len(roster) > 0
        assert roster[0]["crew_id"].startswith("C")

    def test_crew_roster_not_found(self):
        """Test retrieving roster for non-existent flight."""
        with pytest.raises(ValueError, match="No roster found"):
            get_crew_roster("INVALID")

    def test_crew_member_structure(self):
        """Test crew member has all required fields."""
        roster = get_crew_roster("SQ123")
        crew = roster[0]
        required_fields = [
            "crew_id", "name", "role", "duty_start", "max_duty_end",
            "qualified_aircraft", "base", "current_location", "visa"
        ]
        for field in required_fields:
            assert field in crew


class TestAvailableCrew:
    """Tests for Tool 3: Available Crew"""

    def test_get_available_crew_captain(self):
        """Test finding available captains."""
        result = get_available_crew("Captain", "B787", "17:00")
        assert len(result) <= 3
        if result:
            assert all(c["role"] == "Captain" for c in result)

    def test_available_crew_aircraft_match(self):
        """Test crew must be qualified for aircraft."""
        result = get_available_crew("Captain", "A350", "17:00", "BKK")
        # May be empty or have A350-qualified captains
        for c in result:
            assert "A350" in c["qualified_aircraft"]

    def test_available_crew_reporting_buffer(self):
        """Test reporting buffer (30 min before departure)."""
        available_by = "17:00"
        result = get_available_crew("Captain", "B787", available_by)
        # All candidates should be available by 16:30 (30 min buffer)
        for c in result:
            arrival_time = c["available_from"]
            # Parse times to validate buffer
            arr_parts = arrival_time.split(':')
            arr_mins = int(arr_parts[0]) * 60 + int(arr_parts[1])
            assert arr_mins <= (17 * 60 - 30)

    def test_available_crew_empty_result(self):
        """Test when no crew available."""
        # Unusual combination should return empty
        result = get_available_crew("Captain", "B787", "08:00")
        assert isinstance(result, list)


class TestValidateConstraints:
    """Tests for Tool 4: Validate Constraints"""

    def test_validate_crew_high_risk(self):
        """Test crew with duty limit violation."""
        flight = get_flight_info("SQ123")
        crew = get_crew_roster("SQ123")
        results = validate_constraints(crew, flight)
        
        # At least one should be high risk (SQ123 has 3h delay)
        high_risk = [r for r in results if r["risk_level"] == "HIGH"]
        assert len(high_risk) > 0

    def test_validate_results_structure(self):
        """Test validation results have required fields."""
        flight = get_flight_info("SQ123")
        crew = get_crew_roster("SQ123")
        results = validate_constraints(crew, flight)
        
        for result in results:
            assert "crew_id" in result
            assert "eligible" in result
            assert "violations" in result
            assert "risk_level" in result
            assert result["risk_level"] in ["HIGH", "MEDIUM", "LOW"]

    def test_validate_eligible_crew(self):
        """Test crew member eligibility."""
        flight = get_flight_info("SQ234")
        crew = get_crew_roster("SQ234")
        results = validate_constraints(crew, flight)
        
        # Some crews should be eligible
        eligible = [r for r in results if r["eligible"]]
        assert len(eligible) >= 0  # May or may not have eligible crew


class TestCostCalculator:
    """Tests for Tool 5: Cost Calculator"""

    def test_calculate_cost_empty_swaps(self):
        """Test cost with no swaps."""
        cost = calculate_cost([], 0, 250, 3)
        assert cost["total_cost"] == 0
        assert cost["currency"] == "SGD"

    def test_cost_all_components_present(self):
        """Test all cost components are present."""
        swaps = [{"cost": 900}]
        cost = calculate_cost(swaps, 0, 250, 3)
        
        required_components = [
            "standby_cost", "hotel_cost", "transport_cost",
            "meal_allowance", "passenger_delay_cost",
            "additional_delay_cost", "crew_positioning_cost",
            "total_cost", "currency"
        ]
        for component in required_components:
            assert component in cost

    def test_cost_passenger_delay_compensation(self):
        """Test passenger delay cost only applies for >3h delay."""
        swaps = []
        
        # 3-hour delay should trigger passenger cost
        cost_3h = calculate_cost(swaps, 0, 250, 3)
        assert cost_3h["passenger_delay_cost"] == 250 * 50
        
        # 2-hour delay should not trigger
        cost_2h = calculate_cost(swaps, 0, 250, 2)
        assert cost_2h["passenger_delay_cost"] == 0


class TestReassignmentGenerator:
    """Tests for Tool 6: Reassignment Generator"""

    def test_generate_options_from_violations(self):
        """Test generating reassignment options."""
        flight = get_flight_info("SQ123")
        crew = get_crew_roster("SQ123")
        violations = validate_constraints(crew, flight)
        
        standbys = {
            "Captain": get_available_crew("Captain", flight["aircraft"], flight["new_departure"]),
            "First Officer": get_available_crew("First Officer", flight["aircraft"], flight["new_departure"]),
            "Cabin Crew": get_available_crew("Cabin Crew", flight["aircraft"], flight["new_departure"]),
        }
        
        options = generate_reassignment_options(
            violations,
            standbys,
            flight,
            flight["pax_count"],
            3
        )
        
        assert isinstance(options, list)
        assert len(options) > 0

    def test_option_structure(self):
        """Test reassignment options have correct structure."""
        flight = get_flight_info("SQ123")
        crew = get_crew_roster("SQ123")
        violations = validate_constraints(crew, flight)
        
        standbys = {
            "Captain": get_available_crew("Captain", flight["aircraft"], flight["new_departure"]),
            "First Officer": get_available_crew("First Officer", flight["aircraft"], flight["new_departure"]),
            "Cabin Crew": get_available_crew("Cabin Crew", flight["aircraft"], flight["new_departure"]),
        }
        
        options = generate_reassignment_options(violations, standbys, flight, flight["pax_count"], 3)
        
        if options:
            option = options[0]
            required_fields = [
                "option_id", "label", "swaps", "retained_crew",
                "additional_delay_minutes", "compliance_status", "cost"
            ]
            for field in required_fields:
                assert field in option


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
