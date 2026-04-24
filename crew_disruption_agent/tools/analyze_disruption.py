"""Single orchestration tool that runs the full disruption pipeline internally.

Exposes ONE tool to the LLM instead of 6, keeping the entire conversation
well under the 10k input-tokens/min rate limit.  All intermediate results
(flight lookup, roster, constraint validation, standby search, reassignment
generation, cost calculation) are computed in Python — only a compact summary
is returned to the LLM context.
"""
import json
import math
from pathlib import Path
from typing import Dict, Any

from ..utils.time_utils import time_to_minutes
from ..utils.constants import MIN_REST_HOURS

_DATA = Path(__file__).parent.parent / "data"


# ── internal helpers ────────────────────────────────────────────────────────

def _load_json(name: str):
    with open(_DATA / name) as f:
        return json.load(f)


def _validate(crew_member: Dict, new_dep_min: int, flight_duration: int,
              aircraft: str, destination: str, origin: str):
    violations = []
    arrival_min = new_dep_min + flight_duration
    max_duty_min = time_to_minutes(crew_member["max_duty_end"])
    duty_buffer = max_duty_min - arrival_min

    if arrival_min > max_duty_min:
        over = arrival_min - max_duty_min
        violations.append(f"duty+{over}m")

    rest_h = (new_dep_min - time_to_minutes(crew_member["last_rest_end"])) / 60
    if rest_h < MIN_REST_HOURS:
        violations.append(f"rest={rest_h:.1f}h")

    if aircraft not in crew_member.get("qualified_aircraft", []):
        violations.append(f"no-qual:{aircraft}")

    if destination not in crew_member.get("visa", []):
        violations.append(f"no-visa:{destination}")

    if crew_member.get("current_location") != origin:
        violations.append(f"loc:{crew_member.get('current_location')}≠{origin}")

    if violations:
        risk = "HIGH" if duty_buffer < 0 else "HIGH"
    else:
        risk = "MEDIUM" if duty_buffer < 30 else "LOW"

    return {
        "id": crew_member["crew_id"],
        "name": crew_member["name"],
        "role": crew_member["role"],
        "ok": not violations,
        "issues": violations,
        "risk": risk,
        "buf_min": duty_buffer,
    }


def _get_standbys(role: str, aircraft: str, dep_min: int,
                  destination: str, standby_pool: list) -> list:
    buffer = dep_min - 30
    out = []
    for c in standby_pool:
        if (c["role"] == role
                and aircraft in c.get("qualified_aircraft", [])
                and time_to_minutes(c["available_from"]) <= buffer
                and destination in c.get("visa", [])
                and c.get("current_location") == "SIN"):
            out.append(c)
    out.sort(key=lambda x: (time_to_minutes(x["available_from"]), x.get("cost", 0)))
    return out[:2]  # top-2 per role is enough


def _cost(n_swaps: int, swap_cost: int, pax: int,
          delay_h: float, extra_delay_min: int = 0) -> int:
    standby = swap_cost
    transport = n_swaps * 150
    meal = (n_swaps * 30) if delay_h > 4 else 0
    pax_delay = (pax * 50) if delay_h > 3 else 0
    extra = math.ceil(extra_delay_min / 60) * 500
    return standby + transport + meal + pax_delay + extra


# ── public tool ─────────────────────────────────────────────────────────────

def analyze_disruption(flight_no: str, delay_hours: int, new_departure: str = None) -> Dict[str, Any]:
    """Analyse a flight disruption end-to-end and return a compact report.

    Runs flight lookup, crew validation, standby search, and generates up to
    4 reassignment options with costs — all in one call.

    Args:
        flight_no: Flight number, e.g. "SQ123"
        delay_hours: Total delay in whole hours, e.g. 3
        new_departure: Revised departure time in HH:MM (optional).
                       If omitted, computed automatically from
                       original_departure + delay_hours.

    Returns:
        Compact report dict with keys:
          flight   – {no, route, aircraft, pax, orig_dep, new_dep}
          crew     – list of {id, name, role, risk, issues}
          options  – list of {id, label, swaps, extra_delay_min, cost_sgd}
          summary  – plain-text one-liner
    """
    flights = _load_json("flights.json")
    flight = next((f for f in flights if f["flight_no"] == flight_no), None)
    if not flight:
        return {"error": f"Flight {flight_no} not found"}

    # Compute new_departure from original + delay if not explicitly provided
    if not new_departure:
        orig_min = time_to_minutes(flight["original_departure"])
        new_min = (orig_min + delay_hours * 60) % (24 * 60)
        new_departure = f"{new_min // 60:02d}:{new_min % 60:02d}"

    # Override departure with the disrupted time
    flight = {**flight, "new_departure": new_departure}

    rosters = _load_json("rosters.json")
    roster = rosters.get(flight_no, [])
    if not roster:
        return {"error": f"No roster for {flight_no}"}

    standby_pool = _load_json("standby_crew.json")

    dep_min = time_to_minutes(new_departure)
    duration = flight["flight_duration_minutes"]
    # Use country code for visa check (destination_country), fall back to destination
    dest = flight.get("destination_country", flight["destination"])
    orig = flight["origin"]
    aircraft = flight["aircraft"]
    pax = flight.get("pax_count", 250)

    # ── validate all assigned crew ──────────────────────────────────────────
    crew_results = [
        _validate(c, dep_min, duration, aircraft, dest, orig) for c in roster
    ]

    high = [c for c in crew_results if c["risk"] == "HIGH"]
    medium = [c for c in crew_results if c["risk"] == "MEDIUM"]

    # ── find standbys for every affected role ───────────────────────────────
    affected_roles = {c["role"] for c in high + medium}
    standbys_by_role: Dict[str, list] = {}
    for role in affected_roles:
        standbys_by_role[role] = _get_standbys(role, aircraft, dep_min, dest, standby_pool)

    # ── build options ────────────────────────────────────────────────────────
    def _make_option(opt_id: int, label: str, targets: list,
                     extra_delay_min: int = 0) -> Dict:
        swaps = []
        role_idx: Dict[str, int] = {}
        swap_cost_total = 0
        for member in targets:
            role = member["role"]
            pool = standbys_by_role.get(role, [])
            idx = role_idx.get(role, 0)
            if idx < len(pool):
                sb = pool[idx]
                swaps.append({"out": member["id"], "in": sb["crew_id"], "role": role})
                swap_cost_total += sb.get("cost", 0)
                role_idx[role] = idx + 1
        total = _cost(len(swaps), swap_cost_total, pax, delay_hours, extra_delay_min)
        return {
            "id": opt_id,
            "label": label,
            "swaps": swaps,
            "extra_delay_min": extra_delay_min,
            "cost_sgd": total,
        }

    options = []
    if high:
        opt = _make_option(1, "Targeted swap (HIGH only)", high)
        if opt["swaps"]:
            options.append(opt)

    if medium:
        opt = _make_option(2, "Expanded swap (HIGH+MEDIUM)", high + medium)
        if opt["swaps"]:
            options.append(opt)

    opt3 = _make_option(3, "Full crew replacement", crew_results)
    if opt3["swaps"]:
        options.append(opt3)

    # Option 4: further delay if deficit ≤ 120 min
    deficits = [c["buf_min"] for c in high if c["buf_min"] < 0]
    if deficits and min(deficits) >= -120:
        extra = abs(min(deficits)) + 30
        options.append({
            "id": 4,
            "label": f"Further delay +{extra}min (no crew change)",
            "swaps": [],
            "extra_delay_min": extra,
            "cost_sgd": _cost(0, 0, pax, delay_hours + extra / 60, extra),
        })

    # ── compact crew summary ─────────────────────────────────────────────────
    crew_summary = [
        {"id": c["id"], "name": c["name"], "role": c["role"],
         "risk": c["risk"], "issues": c["issues"]}
        for c in crew_results
    ]

    n_high = len(high)
    n_med = len(medium)
    summary = (
        f"{flight_no} delayed {delay_hours}h | "
        f"{n_high} HIGH + {n_med} MEDIUM violations | "
        f"{len(options)} options generated"
    )

    return {
        "flight": {
            "no": flight_no,
            "route": f"{orig}→{dest}",
            "aircraft": aircraft,
            "pax": pax,
            "orig_dep": flight.get("original_departure"),
            "new_dep": new_departure,
        },
        "crew": crew_summary,
        "options": options,
        "summary": summary,
    }
