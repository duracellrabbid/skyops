"""Constants for crew disruption agent."""

# Regulatory limits (in hours)
MAX_DUTY_HOURS_SHORT = 10
MAX_DUTY_HOURS_LONG = 14
MIN_REST_HOURS = 10
REPORTING_BUFFER_MINUTES = 30

# Crew roles
ROLES = ["Captain", "First Officer", "Senior Cabin Crew", "Cabin Crew"]

# Aircraft types
AIRCRAFT_TYPES = ["B787", "B777", "A350", "A320"]

# Cost components (in SGD)
COST_HOTEL_PER_NIGHT = 180
COST_TRANSPORT = 150
COST_MEAL_ALLOWANCE = 30
COST_PASSENGER_DELAY_PER_PAX = 50
COST_ADDITIONAL_DELAY_PER_HOUR = 500
COST_CREW_POSITIONING = 200

# Threshold for cost triggers
DELAY_THRESHOLD_MEAL_HOURS = 4
DELAY_THRESHOLD_PASSENGER_HOURS = 3

# Default values
DEFAULT_PAX_COUNT = 250  # B787 configuration
DEFAULT_BASE = "SIN"
DEFAULT_LOCATION = "SIN"

# Risk level thresholds (duty_buffer_minutes)
RISK_HIGH_BUFFER = 0  # <= 0 → HIGH risk
RISK_MEDIUM_BUFFER = 30  # 0 < buffer <= 30 → MEDIUM
# > 30 → LOW
