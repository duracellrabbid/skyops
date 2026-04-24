# analyze_disruption Tool — Logic Reference

**Location:** `crew_disruption_agent/tools/analyze_disruption.py`

This document explains the internal logic of the `analyze_disruption` tool, the single orchestration point that runs the entire crew disruption analysis pipeline.

---

## Overview

**Purpose:** End-to-end analysis of flight disruptions with automatic:
- Flight validation & schedule updates
- Crew roster validation against regulatory constraints
- Standby crew search & filtering
- Multiple reassignment strategy generation
- Cost calculation for each option

**Why Single Tool?** Keeps token usage low by running all pipeline steps in Python, returning only a compact summary to the LLM.

**Exposed Interface:** One function
```python
analyze_disruption(flight_no: str, delay_hours: int, new_departure: str = None) → Dict
```

---

## Pipeline Architecture

### Step 1: Flight Lookup & Schedule Update
```
Input: flight_no, delay_hours, [optional] new_departure
       ↓
Load flights.json, find flight by flight_no
       ↓
Compute new_departure (if not provided):
  new_departure = (original_departure + delay_hours * 60) % 1440 minutes
       ↓
Override flight record with revised departure time
Output: Flight dict with new_departure set
```

**Time Calculation Example:**
- Original departure: `14:00` (840 minutes from midnight)
- Delay: 3 hours (180 minutes)
- New departure: `17:00` (840 + 180 = 1020 minutes)

### Step 2: Crew Roster Retrieval
```
Input: flight_no
       ↓
Load rosters.json
       ↓
Lookup roster[flight_no]
       ↓
Output: List of assigned crew members with full profiles
        (id, name, role, duty times, qualifications, visas, location)
```

### Step 3: Crew Validation (Constraint Checking)
```
For each crew member:
  1. Check duty time limit
  2. Check minimum rest hours
  3. Check aircraft qualification
  4. Check visa for destination
  5. Check current location matches origin
  
Output: Risk classification (HIGH, MEDIUM, LOW)
        + List of violations per crew member
```

**Validation Order (Important):**
1. **Duty Time:** `arrival_time > max_duty_end` → `HIGH` risk (violation)
2. **Rest:** `hours_since_last_rest < 10h` → `HIGH` risk (violation)
3. **Aircraft Qualification:** Aircraft not in crew's qualified list → violation
4. **Visa:** Destination country not in crew's visa list → violation
5. **Location:** Current location ≠ flight origin → violation

**Risk Levels:**
- `HIGH` — Any violation (crew cannot operate)
- `MEDIUM` — No violations but duty buffer < 30 min
- `LOW` — No violations + duty buffer ≥ 30 min

### Step 4: Standby Crew Search & Filtering
```
For each role with HIGH or MEDIUM violations:
  Load standby_crew.json
  Filter by:
    • Role matches
    • Aircraft qualified
    • Available ≥ 30 min before departure
    • Visa includes destination
    • Current location = "SIN"
  Sort by (available_from, cost)
  Return top-2 candidates
Output: standby_by_role = {role: [candidates...]}
```

**30-Minute Buffer:** Accounting for check-in & boarding
```
Available time must satisfy: available_from ≤ (departure_time - 30 min)
```

### Step 5: Reassignment Strategy Generation
```
Generate up to 4 options:
  Option 1: Targeted (HIGH violations only)
  Option 2: Expanded (HIGH + MEDIUM violations)
  Option 3: Full replacement (all crew)
  Option 4: Further delay (if viable)

For each option:
  - Identify affected crew
  - Assign standbys from filtered pool
  - Calculate total cost
  - Record swaps (out_id → in_id)
Output: Options list with cost breakdown
```

### Step 6: Cost Calculation
```
Cost = standby_cost + transport + meals + pax_delay + extra_delay

Where:
  standby_cost = sum of standby crew costs
  transport    = #swaps × SGD 150/person
  meals        = #swaps × SGD 30/person (only if delay > 4h)
  pax_delay    = pax_count × SGD 50/pax (only if delay > 3h)
  extra_delay  = ceil(extra_delay_min / 60) × SGD 500/hour
```

**Example (Option 1: Targeted Swap):**
```
Scenario:
  - 2 crew swaps
  - Standby cost: SGD 800
  - Delay: 3 hours → meals NOT applied (≤ 4h)
  - Delay: 3 hours → pax_delay applies (> 3h)
  - 250 passengers

Cost Breakdown:
  standby_cost = 800
  transport = 2 × 150 = 300
  meals = 0 (delay ≤ 4h)
  pax_delay = 250 × 50 = 12,500
  extra_delay = 0
  ─────────────────────
  TOTAL = 13,600 SGD
```

---

## Helper Functions (Internal)

### `_load_json(name: str) → list/dict`
Loads mock data from `data/` directory.
- **Inputs:** `"flights.json"`, `"rosters.json"`, `"standby_crew.json"`
- **Returns:** Parsed JSON object

### `_validate(crew_member, new_dep_min, flight_duration, aircraft, destination, origin) → dict`
Validates single crew member against new flight schedule.

**Returns:**
```python
{
    "id": "C001",
    "name": "John Doe",
    "role": "Captain",
    "ok": False,  # Has violations?
    "issues": ["duty+45m", "rest=8.5h"],  # List of violations
    "risk": "HIGH",  # HIGH, MEDIUM, LOW
    "buf_min": -45,  # Duty buffer in minutes (negative = over)
}
```

### `_get_standbys(role, aircraft, dep_min, destination, standby_pool) → list`
Filters standby crew for a specific role.

**Filters Applied:**
1. Role matches exactly
2. Aircraft in qualified_aircraft list
3. `available_from ≤ (dep_min - 30 min)`
4. Destination in visa list
5. current_location = "SIN"

**Sorting:** By (available_from, cost) → cheapest available first

**Returns:** Top 2 candidates per role

### `_cost(n_swaps, swap_cost, pax, delay_h, extra_delay_min) → int`
Calculates total disruption cost in SGD.

**Formula:**
```python
standby   = swap_cost (sum of crew costs)
transport = n_swaps × 150
meal      = n_swaps × 30  if delay_h > 4 else 0
pax_delay = pax × 50      if delay_h > 3 else 0
extra     = ceil(extra_delay_min / 60) × 500
──────────────────────────────────────────────────
TOTAL = standby + transport + meal + pax_delay + extra
```

---

## Public Interface

### Input Parameters

```python
analyze_disruption(
    flight_no: str,           # e.g., "SQ123"
    delay_hours: int,         # e.g., 3 (whole hours only)
    new_departure: str = None # optional "HH:MM" override
)
```

**Parameters:**
- **flight_no** — Flight identifier (required, e.g., "SQ123")
- **delay_hours** — Integer hours of delay (required, e.g., 3)
- **new_departure** — Override computed departure time (optional)
  - Format: `"HH:MM"` in 24-hour format
  - If omitted: auto-computed from original_departure + delay_hours

### Output Structure

```python
{
    "flight": {
        "no": "SQ123",
        "route": "SIN→BKK",
        "aircraft": "B787",
        "pax": 250,
        "orig_dep": "14:00",
        "new_dep": "17:00"
    },
    "crew": [
        {
            "id": "C001",
            "name": "John Doe",
            "role": "Captain",
            "risk": "HIGH",
            "issues": ["duty+45m"]
        },
        ...
    ],
    "options": [
        {
            "id": 1,
            "label": "Targeted swap (HIGH only)",
            "swaps": [
                {"out": "C001", "in": "S101", "role": "Captain"}
            ],
            "extra_delay_min": 0,
            "cost_sgd": 13600
        },
        ...
    ],
    "summary": "SQ123 delayed 3h | 1 HIGH + 2 MEDIUM violations | 3 options generated"
}
```

---

## Reassignment Options

The tool generates **up to 4 strategic options:**

### Option 1: Targeted Swap (HIGH violations only)
- **Target:** Crew with HIGH risk violations only
- **Swaps:** Minimal, surgical replacements
- **Cost:** Lowest (fewest swaps)
- **Ideal For:** Small violations affecting 1–2 crew
- **Condition:** Only generated if HIGH violations exist

### Option 2: Expanded Swap (HIGH + MEDIUM violations)
- **Target:** Both HIGH and MEDIUM risk crew
- **Swaps:** More comprehensive
- **Cost:** Higher than Option 1
- **Ideal For:** Multiple compliance issues
- **Condition:** Only generated if MEDIUM violations exist

### Option 3: Full Crew Replacement
- **Target:** All assigned crew replaced
- **Swaps:** Complete roster turnover
- **Cost:** Highest (all crew changed)
- **Ideal For:** Widespread issues or operational reset
- **Always Generated** (unless no standbys available)

### Option 4: Further Delay (No Crew Change)
- **Strategy:** Delay flight further vs. swapping crew
- **Swaps:** None (crew stays same)
- **Cost:** Only extra delay costs (pax compensation, hotel)
- **Condition:** Only generated if duty deficit ≤ 120 minutes
  - Example: If Captain needs 45 more minutes, delay flight 75 min (45 + 30 buffer)
  - NOT offered if duty gap is > 120 min (too risky)

---

## Data Dependencies

### flights.json Structure
```json
{
    "flight_no": "SQ123",
    "route": "SIN-BKK",
    "origin": "SIN",
    "destination": "BKK",
    "destination_country": "TH",
    "original_departure": "14:00",
    "original_arrival": "15:30",
    "flight_duration_minutes": 90,
    "aircraft": "B787",
    "pax_count": 250
}
```

### rosters.json Structure
```json
{
    "SQ123": [
        {
            "crew_id": "C001",
            "name": "John Doe",
            "role": "Captain",
            "max_duty_end": "18:00",
            "last_rest_end": "06:00",
            "qualified_aircraft": ["B787", "B777"],
            "current_location": "SIN",
            "visa": ["TH", "MY", "ID"]
        }
    ]
}
```

### standby_crew.json Structure
```json
[
    {
        "crew_id": "S101",
        "name": "Jane Smith",
        "role": "Captain",
        "available_from": "15:00",
        "available_by": "22:00",
        "cost": 800,
        "qualified_aircraft": ["B787", "B777", "A350"],
        "current_location": "SIN",
        "visa": ["TH", "MY", "ID", "AU"]
    }
]
```

---

## Example Flow

### Scenario: SQ123 with 3-hour delay

**Input:**
```python
analyze_disruption("SQ123", delay_hours=3)
```

**Pipeline Execution:**

1. **Flight Lookup**
   - Found: SQ123 (SIN→BKK, B787, 250 pax)
   - Original departure: 14:00
   - New departure: 14:00 + 3h = **17:00**

2. **Crew Validation**
   - C001 (Captain): arrival 18:30 (17:00 + 90 min)
     - Max duty end: 18:00 → VIOLATION (30 min over)
     - Risk: **HIGH**
   - C002 (First Officer): arrival 18:30
     - Max duty end: 19:00 → OK (30 min buffer)
     - Risk: **MEDIUM** (< 30 min buffer)
   - C003 (Cabin Crew): arrival 18:30
     - Max duty end: 20:00 → OK (90 min buffer)
     - Risk: **LOW**

3. **Standby Search**
   - Captain candidates: [S101 (available 15:00), S102 (available 15:30)]
   - First Officer candidates: [S103 (available 16:00)]
   - Cabin Crew: Not needed (LOW risk)

4. **Option Generation**
   - **Option 1 (Targeted):** Replace C001 only
     - Swap: C001 → S101
     - Cost: 800 (standby) + 150 (transport) + 12,500 (pax delay) = **13,450 SGD**
   
   - **Option 2 (Expanded):** Replace C001, C002
     - Swaps: C001 → S101, C002 → S103
     - Cost: 1,600 + 300 + 12,500 = **14,400 SGD**
   
   - **Option 3 (Full):** Replace all three
     - Swaps: C001 → S101, C002 → S103, C003 → S104
     - Cost: 2,400 + 450 + 12,500 = **15,350 SGD**
   
   - **Option 4 (Delay):** Delay further 75 min (cover 45 min over + 30 buffer)
     - Cost: 12,500 (pax) + 500×1 (extra hour) = **13,000 SGD** ← CHEAPEST

**Output:**
```json
{
    "flight": {
        "no": "SQ123",
        "route": "SIN→BKK",
        "aircraft": "B787",
        "pax": 250,
        "orig_dep": "14:00",
        "new_dep": "17:00"
    },
    "crew": [
        {"id": "C001", "name": "John", "role": "Captain", "risk": "HIGH", "issues": ["duty+30m"]},
        {"id": "C002", "name": "Jane", "role": "FO", "risk": "MEDIUM", "issues": []},
        {"id": "C003", "name": "Mike", "role": "CC", "risk": "LOW", "issues": []}
    ],
    "options": [
        {"id": 1, "label": "Targeted", "swaps": [{"out": "C001", "in": "S101", "role": "Captain"}], "extra_delay_min": 0, "cost_sgd": 13450},
        {"id": 2, "label": "Expanded", "swaps": [...], "extra_delay_min": 0, "cost_sgd": 14400},
        {"id": 3, "label": "Full", "swaps": [...], "extra_delay_min": 0, "cost_sgd": 15350},
        {"id": 4, "label": "Delay +75min", "swaps": [], "extra_delay_min": 75, "cost_sgd": 13000}
    ],
    "summary": "SQ123 delayed 3h | 1 HIGH + 1 MEDIUM violations | 4 options generated"
}
```

---

## Edge Cases & Constraints

| Scenario | Behavior |
|----------|----------|
| Flight not found | Return `{"error": "Flight {no} not found"}` |
| No roster | Return `{"error": "No roster for {no}"}` |
| No standby available | Option not generated (fewer options) |
| Duty deficit > 120 min | Option 4 (delay) NOT offered |
| Delay ≤ 3h | Passenger delay cost = 0 |
| Delay ≤ 4h | Meal allowance = 0 |
| Delay crosses midnight | Arrival time wraps (% 1440 minutes) |

---

## Performance Notes

- **Time Complexity:** O(crew × standby) for validation & search
- **Typical Runtime:** < 100 ms for 10 crew + 20 standby
- **Token Usage:** ~2-3k tokens for full report (LLM sees summary only)
- **Memory:** ~1 MB for all data loaded

---

## Testing the Tool

### Direct Python Test
```python
from tools.analyze_disruption import analyze_disruption

# Test Case 1: Normal disruption
result = analyze_disruption("SQ123", delay_hours=3)
assert result["flight"]["no"] == "SQ123"
assert len(result["options"]) > 0

# Test Case 2: With explicit new_departure
result = analyze_disruption("SQ123", delay_hours=3, new_departure="18:00")
assert result["flight"]["new_dep"] == "18:00"

# Test Case 3: Invalid flight
result = analyze_disruption("INVALID", delay_hours=1)
assert "error" in result
```

### Via Agent CLI
```bash
adk run agent.py
# Prompt: "Analyze flight SQ123 with a 3-hour delay"
```

---

## Maintenance & Debugging

### Add Logging
```python
import logging
log = logging.getLogger(__name__)

def analyze_disruption(...):
    log.info(f"Analyzing {flight_no} with {delay_hours}h delay")
    log.debug(f"Found {len(high)} HIGH violations")
    ...
```

### Trace Tool Execution
Add debug output to see intermediate results:
```python
print(f"Crew validation results: {crew_results}")
print(f"Standby pool: {standbys_by_role}")
print(f"Generated {len(options)} options")
```

### Monitor Cost Calculations
```python
total = _cost(len(swaps), swap_cost_total, pax, delay_hours, extra_delay_min)
print(f"Cost breakdown: {n_swaps} swaps × {swap_cost_total/n_swaps} = ...")
```

---

## Reference Links

- **Time Utils:** `utils/time_utils.py` — `time_to_minutes()`, `minutes_to_time()`
- **Constants:** `utils/constants.py` — `MIN_REST_HOURS` (10), crew roles
- **Models:** `models/` — Pydantic schemas for validation
- **Tests:** `tests/` — Unit tests for each helper
