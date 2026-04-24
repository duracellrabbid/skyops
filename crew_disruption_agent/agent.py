"""Root ADK Agent for Crew Disruption Management.

Uses a single analyze_disruption tool to stay within the 10k input-token/min
rate limit — all pipeline steps run in Python, only a compact report goes back
to the LLM context.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_core import core_schema as _core_schema
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm, LiteLLMClient

# ── Serialization fix for adk web ────────────────────────────────────────────
# LiteLLMClient is a plain Python class (not a Pydantic model), so adk web's
# session serializer crashes with PydanticSerializationError.  Inject a
# minimal Pydantic core schema so it serialises as {} and re-constructs as a
# fresh LiteLLMClient() on deserialisation.  Then force LiteLlm to rebuild its
# cached schema so it picks up the patch.
def _litellm_client_schema(cls, source_type, handler):
    return _core_schema.no_info_plain_validator_function(
        lambda x: x if isinstance(x, cls) else cls(),
        serialization=_core_schema.plain_serializer_function_ser_schema(
            lambda x: {}, info_arg=False
        ),
    )

LiteLLMClient.__get_pydantic_core_schema__ = classmethod(_litellm_client_schema)
LiteLlm.model_rebuild(force=True)
# ─────────────────────────────────────────────────────────────────────────────

from .tools.analyze_disruption import analyze_disruption

# Load .env, overriding shell env vars set by other projects
load_dotenv(dotenv_path=Path(__file__).parent / ".env", override=True)

# Clear any localhost proxy that would misdirect LiteLLM
if os.environ.get("ANTHROPIC_BASE_URL", "").startswith("http://localhost"):
    del os.environ["ANTHROPIC_BASE_URL"]

root_agent = LlmAgent(
    model=LiteLlm(model="anthropic/claude-haiku-4-5-20251001"),
    name="crew_disruption_agent",
    description="Resolves Singapore Airlines crew disruptions with regulatory compliance and cost analysis.",
    instruction=(
        "You are a crew scheduling assistant for Singapore Airlines. "
        "When a user reports a disruption, call analyze_disruption with the "
        "flight number and delay in whole hours. "
        "new_departure is optional — omit it and the tool computes it automatically. "
        "\n\n"
        "Format your response as a polished Markdown report with these sections:\n\n"
        "## ✈️ Flight Disruption Report\n"
        "A one-line flight summary: flight number, route, aircraft, PAX count, "
        "original → revised departure.\n\n"
        "## 👥 Crew Status\n"
        "A Markdown table with columns: | # | ID | Name | Role | Risk | Issues |\n"
        "Risk values must be rendered as bold coloured labels: "
        "**🔴 HIGH**, **🟡 MEDIUM**, or **🟢 LOW**.\n"
        "Issues should be a comma-separated inline list, or `—` if none.\n\n"
        "## 🔄 Reassignment Options\n"
        "A Markdown table with columns: "
        "| # | Strategy | Crew Changes | Add. Delay | Est. Cost (SGD) |\n"
        "Each swap must be written as `OUT → IN` (e.g. `C007 → S101`); "
        "list multiple swaps separated by ` · `.\n"
        "If there are no swaps (delay option), write `—` in Crew Changes.\n"
        "Additional delay should be `0 min` or `+X min`.\n"
        "Cost must be formatted as `SGD X,XXX`.\n\n"
        "## 📋 Summary\n"
        "One sentence highlighting the recommended option (lowest cost / least disruption)."
    ),
    tools=[analyze_disruption],
)

