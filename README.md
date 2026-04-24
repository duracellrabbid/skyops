# Crew Disruption Management Agent

**An AI-powered crew scheduling assistant using Google ADK** that resolves airline flight disruptions by identifying impacted crew, validating regulatory compliance, finding replacements, and recommending reassignment options with cost analysis.

**LLM:** Anthropic Claude Haiku 4.5 (via LiteLLM)
**Tools:** Single `analyze_disruption` tool with internal pipeline orchestration

## Quick Start

### 1. Prerequisites
- Python 3.10+
- `pip` and `venv`
- Anthropic API key ([get one here](https://console.anthropic.com/))

### 2. Initialize Project
```bash
cd crew_disruption_agent
pip install -r requirements.txt
echo 'ANTHROPIC_API_KEY="sk-ant-your-key-here"' > .env
```

### 3. View Implementation Plan
See [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md) for detailed step-by-step instructions covering:
- Project setup (Phase 1)
- Data models (Phase 2)
- Tool implementation (Phase 3)
- Root agent configuration (Phase 4)
- Mock data (Phase 5)
- Utilities (Phase 6)
- Testing (Phase 7)
- Running the agent (Phase 8)

### 4. Run the Agent

**CLI mode (interactive):**
```bash
adk run crew_disruption_agent
# Type prompts like: "Analyze SQ123 with 3-hour delay"
```

**Web UI (development):**
```bash
# From parent directory of crew_disruption_agent/
adk web --port 8000
# Open http://localhost:8000 in browser
```

## Technical Architecture

The system is composed of **6 independent tools** orchestrated by a **Google ADK root agent**:

1. **Tool 1: Flight Info** — Look up flight schedules and revised times
2. **Tool 2: Crew Roster** — Retrieve assigned crew for a flight
3. **Tool 3: Available Crew** — Find qualified standby replacements
4. **Tool 4: Validate Constraints** — Check regulatory compliance (duty limits, rest, visas, etc.)
5. **Tool 5: Cost Calculator** — Calculate operational costs (standby, hotels, delays, etc.)
6. **Tool 6: Reassignment Generator** — Create 4 reassignment options ranked by feasibility

The **Google ADK agent** automatically:
- Decides which tools to call and in what order
- Passes tool outputs as inputs to subsequent tools
- Reasons about results using Gemini LLM
- Synthesizes findings into a natural language planner report

## Key Features

✓ **Automatic tool orchestration** — ADK handles tool sequencing & reasoning  
✓ **Regulatory compliance validation** — 6 hard rules (duty time, rest, visas, etc.)  
✓ **Cost breakdown** — 7 cost components tracked separately  
✓ **4 reassignment strategies** — Ranging from minimal swaps to full replacement  
✓ **Risk assessment** — HIGH/MEDIUM/LOW per crew member  
✓ **CLI & Web UI** — Test locally before deployment  
✓ **Deployable** — Cloud Run, GKE, or Agent Runtime  

## Project Structure

```
crew_disruption_agent/
├── agent.py                    # Root ADK agent (main file)
├── .env                        # API keys
├── tools/                      # 6 tool functions
├── models/                     # Pydantic schemas
├── data/                       # Mock data (JSON)
├── utils/                      # Helper utilities
└── tests/                      # Unit & integration tests
```

## Example Usage

```
User: "Analyze flight SQ123 with a 3-hour delay"

Agent:
1. Fetches SQ123 flight details
2. Retrieves assigned crew roster
3. Validates each crew member's constraints
4. Identifies 2 crew members in violation (high duty time)
5. Finds available replacements per role
6. Generates 4 reassignment options
7. Calculates cost for each option
8. Returns formatted report:

────────────────────────────────────────
DISRUPTION CASE: SQ123 SIN → BKK
Delay: +3 hours | Revised departure: 17:00
Impacted crew: 10 | Overall risk: HIGH

CREW STATUS:
✗ C001 Capt. Ahmad Riza      — Exceeds max duty by 1h [HIGH]
✗ C002 FO Sarah Lim          — Exceeds max duty by 1h [HIGH]
✓ C003–C010                  — Compliant

OPTION 1: Targeted Crew Swap
├─ Swaps: 2 crew members
├─ Retention: 8 crew
├─ Compliance: FULLY_COMPLIANT
├─ Cost: SGD 2,450
└─ Rec: ✓ RECOMMENDED
────────────────────────────────────────
```

## Development Workflow

1. **Define models** → Pydantic types for validation
2. **Create mock data** → JSON files (flights, rosters, standby)
3. **Implement tools** → 6 Python functions
4. **Configure agent** → Set up root ADK agent with tools
5. **Test locally** → `adk run` or `adk web`
6. **Deploy** → `adk deploy` for production

## References

- **Full Spec**: [CLAUDE.md](CLAUDE.md) — Complete specification for all 6 tools
- **Implementation Plan**: [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) — Detailed step-by-step guide
- **Workspace Instructions**: [.github/copilot-instructions.md](.github/copilot-instructions.md) — Agent context
- **Google ADK Docs**: [adk.dev](https://adk.dev/)
- **Multi-tool Tutorial**: [Multi-tool Agent](https://adk.dev/tutorials/multi-tool-agent/)

## Regulatory Reference

- **Max duty time:** 10h short-haul, 14h long-haul (from duty start)
- **Min rest between duties:** 10 hours
- **Standby reporting buffer:** 30 minutes minimum before departure
- **Aircraft qualification:** Crew must hold type rating for aircraft
- **Visa constraints:** Destination country in crew visa list
- **Base constraints:** Crew current location must match flight origin

## Mock Data Conventions

- **Crew IDs**: `C001–C999` (assigned), `S101–S999` (standby)
- **Aircraft**: `B787`, `B777`, `A350`, `A320` (ICAO codes)
- **Times**: `HH:MM` format in local airport timezone
- **Visas**: ISO 3166-1 alpha-2 codes (`TH`, `MY`, `ID`, `AU`, etc.)
- **Costs**: All in SGD (Singapore Dollars)
- **Default pax**: 250 per B787 flight

## Out of Scope (Hackathon)

- Real-time integration with airline roster systems
- Multi-flight cascading disruption analysis
- Union rules, crew preferences, or seniority bidding
- Live airport slot management or capacity constraints
- Audio/video interaction (CLI & web UI only)

## Next Steps

1. Read [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md)
2. Follow phases 1–5 for setup and scaffolding
3. Implement the 6 tools and configure the agent
4. Test locally, then deploy to Cloud Run or GKE

---

**Built for Singapore Airlines Hackathon**  
*Powered by Google ADK & Gemini LLM*
