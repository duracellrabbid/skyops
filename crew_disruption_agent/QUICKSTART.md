# Quick Start Guide — Crew Disruption Agent

Everything is scaffolded and ready to run! Follow these steps to get started.

## Step 1: Get Your Anthropic API Key

1. Visit [Anthropic Console](https://console.anthropic.com/)
2. Navigate to "API Keys" and create a new key  
3. Copy the key (starts with `sk-ant-`)

## Step 2: Create .env File

```bash
cd crew_disruption_agent
cp .env.example .env
# Edit .env and paste your Anthropic API key
echo 'ANTHROPIC_API_KEY="sk-ant-your-actual-key-here"' > .env
```

## Step 3: Install Dependencies

```bash
# From crew_disruption_agent directory
pip install -r requirements.txt
```

This installs:
- `google-adk` — Agent Development Kit
- `litellm` — LLM abstraction layer
- `anthropic` — Anthropic SDK
- `pydantic` — Data validation
- `pytest` — Testing framework
- Plus Python dotenv

## Step 4: Run Tests (Optional)

Verify everything works:

```bash
pytest tests/ -v
```

Expected output: All tests should pass ✓

## Step 5: Run the Agent

### Option A: CLI Interactive Mode (Recommended)
```bash
adk run agent.py
```

At the prompt, ask questions like:
```
> Analyze the crew disruption for flight SQ123 that has a 3-hour delay
```

### Option B: Web UI (Development)
```bash
# From parent directory (hackathon/)
cd ..
adk web --port 8000 --agents crew_disruption_agent
# Open http://localhost:8000 in browser
```

Select the agent, then chat!

## What Each Files Does

### Core Agent
- **agent.py** — Root ADK agent with Claude Haiku 4.5 (main entry point)

### Single Tool
- **tools/analyze_disruption.py** — Orchestrates full 6-step pipeline internally:
  - Flight info lookup
  - Crew roster retrieval
  - Regulatory constraint validation
  - Standby crew search
  - Cost calculation
  - Reassignment generation

### Supporting Modules (Called by analyze_disruption)
- **tools/flight_info.py** — Flight data access
- **tools/crew_roster.py** — Roster data access
- **tools/crew_available.py** — Standby filtering logic
- **tools/validate_constraints.py** — Compliance checking
- **tools/cost_calculator.py** — Cost computations
- **tools/reassignment_gen.py** — Solution generation
- **models/** — Pydantic data schemas
- **utils/** — Time conversion & constants
- **data/** — Mock JSON data (flights, rosters, standby crew)
- **tests/** — Unit & integration tests
- **api/main.py** — Optional FastAPI endpoints

## Testing Individual Tools

```python
# Test the full pipeline via analyze_disruption
from tools.analyze_disruption import analyze_disruption

result = analyze_disruption(
    flight_no="SQ123",
    delay_hours=3,
    disruption_type="delay"
)

print(result)
```

Or test individual components:

```python
# Test components directly
from tools.flight_info import get_flight_info
from tools.crew_roster import get_crew_roster
from tools.validate_constraints import validate_constraints

flight = get_flight_info("SQ123")
crew = get_crew_roster("SQ123")
violations = validate_constraints(crew, flight)

print("Flight:", flight["flight_no"])
print("Violations:", violations)
```

## Example: Full Analysis

The agent automatically orchestrates the full pipeline:

```bash
adk run agent.py
# Prompt: "Analyze flight SQ123 with a 3-hour delay"
```

The agent will:
1. **Fetch flight details** for SQ123
2. **Load the crew roster** assigned to SQ123
3. **Validate constraints** (duty time, rest, visas, aircraft, location)
4. **Find standby crew** who are qualified, available, and compliant
5. **Calculate costs** (hotel, transport, meal allowance, passenger delay, crew positioning, etc.)
6. **Generate 4 reassignment options** with cost breakdowns

Result: A concise report with crew status table and recommended options.

## Project Structure

```
crew_disruption_agent/
├── agent.py                    ← Root agent (Claude Haiku 4.5)
├── .env                        ← Your Anthropic API key
├── requirements.txt
├── tools/
│   ├── analyze_disruption.py   ← Main orchestration tool (exposed to LLM)
│   ├── flight_info.py          ← Step 1: Flight lookup
│   ├── crew_roster.py          ← Step 2: Roster retrieval
│   ├── validate_constraints.py ← Step 3: Compliance check
│   ├── crew_available.py       ← Step 4: Standby search
│   ├── cost_calculator.py      ← Step 5: Cost calculation
│   └── reassignment_gen.py     ← Step 6: Option generation
├── models/                     ← Data schemas
│   ├── disruption.py
│   ├── crew.py
│   └── option.py
├── data/                       ← Mock data
│   ├── flights.json            ← 3 sample flights
│   ├── rosters.json            ← Assigned crew
│   └── standby_crew.json       ← 10 standby crew
├── utils/                      ← Helpers
│   ├── time_utils.py           ← Time conversion
│   └── constants.py            ← Constants
├── tests/                      ← Unit & integration tests
│   ├── test_tools.py
│   └── test_integration.py
└── api/                        ← FastAPI wrapper
    └── main.py
```

## Sample Mock Data

### Flights
- **SQ123** — SIN → BKK, B787, 3-hour delay
- **SQ234** — SIN → KUL, A350, 2-hour delay
- **SQ345** — SIN → CNX, B777, 1.5-hour delay

### Assigned Crew
Each flight has 2-4 assigned crew (Captain, First Officer, Cabin Crew)

### Standby Crew
10 standby crew in SIN base, various roles and aircraft qualifications

## Troubleshooting

### "GOOGLE_API_KEY not found"
- Ensure `.env` file exists with your key
- Check: `cat .env` should show your key

### "Module not found" errors
- Make sure you're in the `crew_disruption_agent/` directory
- Or add parent dir to PYTHONPATH: `export PYTHONPATH=$PYTHONPATH:..`

### Tests fail
- Run from `crew_disruption_agent/` directory
- Ensure all data files exist in `data/`

### adk not found
- Reinstall: `pip install google-adk`
- Check: `adk --version`

## Next Steps

1. **Explore the code** — Read through `agent.py` to understand the architecture
2. **Run tests** — `pytest tests/ -v` to validate everything works
3. **Try the CLI** — `adk run agent.py` for interactive testing
4. **Use the API** — `uvicorn api.main:app --reload` for HTTP endpoints
5. **Modify mock data** — Edit `data/flights.json`, `data/rosters.json` to test different scenarios

## Learn More

- **Full Spec**: [CLAUDE.md](../CLAUDE.md)
- **Implementation Plan**: [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md)
- **Google ADK Docs**: [adk.dev](https://adk.dev/)
- **About tools**: See docstrings in `tools/*.py`

---

**Ready to go!** Pick an option (CLI, Web, or API) and start testing the agent. 🚀
