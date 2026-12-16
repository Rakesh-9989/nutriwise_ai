import re
from typing import Any, Dict, List, Optional, TypedDict
from langgraph.graph import END, START, StateGraph
from app.core.config import settings
from app.services.diet_planner import evaluate_medical_risks, generate_diet_plan_data


class DietAgentState(TypedDict):
    """State passed across nodes in the LangGraph diet-planning agent."""

    profile: Dict[str, Any]
    prescription: Optional[Dict[str, Any]]
    db_foods: List[Dict[str, Any]]
    duration_mode: str
    requested_days: Optional[int]
    user_requirement: str
    selected_days: int
    duration_reason: str
    agent_summary: str
    risk_flags: List[str]
    plan_data: Dict[str, Any]


def _extract_explicit_days(requirement_text: str) -> Optional[int]:
    """Parse explicit day/week/month durations from natural-language user requirements."""
    text = requirement_text.lower()
    day_match = re.search(r"\b(\d{1,2})\s*(?:day|days)\b", text)
    if day_match:
        return max(1, min(90, int(day_match.group(1))))

    week_match = re.search(r"\b(\d{1,2})\s*(?:week|weeks)\b", text)
    if week_match:
        return max(1, min(90, int(week_match.group(1)) * 7))

    month_match = re.search(r"\b(\d{1})\s*(?:month|months)\b", text)
    if month_match:
        return max(1, min(90, int(month_match.group(1)) * 30))

    return None


def _rule_based_duration_decision(
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    user_requirement: str,
) -> tuple[int, str]:
    """Deterministically select an appropriate duration when AI Auto mode is requested."""
    explicit_days = _extract_explicit_days(user_requirement)
    if explicit_days is not None:
        return (
            explicit_days,
            f"AI Agent matched your explicit requirement of {explicit_days} day(s).",
        )

    req_low = user_requirement.lower()
    conditions = " ".join(
        [c.lower() for c in profile.get("health_conditions", [])]
        + [((prescription or {}).get("diagnosis") or "").lower()]
    )
    meds = (prescription or {}).get("medications", [])

    if any(k in req_low for k in ("short", "quick", "trial", "starter", "acidity", "recovery", "reset")):
        return (
            7,
            "AI Agent selected 7 days as a gentle short-term starter schedule matching your immediate requirement.",
        )

    chronic_keywords = ("diabetes", "hypertension", "blood pressure", "cholesterol", "thyroid", "pcos", "kidney", "heart")
    if any(k in req_low for k in ("long term", "long-term", "chronic", "sustainable", "habit", "steady", "weight")) or any(
        k in conditions for k in chronic_keywords
    ):
        if meds or any(k in conditions for k in ("diabetes", "hypertension", "cholesterol", "thyroid")):
            return (
                30,
                "AI Agent selected 30 days because chronic metabolic conditions and ongoing medications benefit from steady, long-term meal consistency.",
            )
        return (
            21,
            "AI Agent selected 21 days to build a sustainable routine tailored to your health profile.",
        )

    if meds or conditions.strip():
        return (
            14,
            "AI Agent selected 14 days to balance nutritional adaptation with your recorded health profile and prescription.",
        )

    return (
        14,
        "AI Agent selected 14 days as a balanced two-week nutrition cycle based on your profile.",
    )


async def _try_llm_duration_refinement(
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    user_requirement: str,
    fallback_days: int,
    fallback_reason: str,
) -> tuple[int, str]:
    """Optionally use ChatOpenAI when an API key is configured, bounded by strict 1-90 day rules."""
    if not settings.OPENAI_API_KEY:
        return fallback_days, fallback_reason

    try:
        from langchain_openai import ChatOpenAI
        from pydantic import BaseModel, Field

        class DurationDecision(BaseModel):
            days: int = Field(ge=1, le=90)
            reason: str

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
        structured = llm.with_structured_output(DurationDecision)
        prompt = (
            "Select an informational diet plan duration between 1 and 90 days based on the user's "
            "requirement, health conditions, and confirmed prescription diagnosis. Do not diagnose.\n"
            f"User requirement: {user_requirement or 'General balanced nutrition'}\n"
            f"Health conditions: {profile.get('health_conditions', [])}\n"
            f"Prescription diagnosis: {(prescription or {}).get('diagnosis', '')}\n"
            f"Baseline suggestion: {fallback_days} days ({fallback_reason})"
        )
        decision = await structured.ainvoke(prompt)
        return max(1, min(90, int(decision.days))), decision.reason.strip() or fallback_reason
    except Exception:
        return fallback_days, fallback_reason


async def analyze_requirement_node(state: DietAgentState) -> Dict[str, Any]:
    """Select or validate the diet plan duration according to the user's requirement."""
    mode = state.get("duration_mode", "custom")
    requested_days = state.get("requested_days")
    requirement = (state.get("user_requirement") or "").strip()

    if mode == "custom" and requested_days is not None:
        days = max(1, min(90, int(requested_days)))
        reason = (
            f"Custom {days}-day duration set by user"
            + (f" for requirement: '{requirement}'." if requirement else ".")
        )
        return {
            "selected_days": days,
            "duration_reason": reason,
        }

    fallback_days, fallback_reason = _rule_based_duration_decision(
        state["profile"],
        state.get("prescription"),
        requirement,
    )
    days, reason = await _try_llm_duration_refinement(
        state["profile"],
        state.get("prescription"),
        requirement,
        fallback_days,
        fallback_reason,
    )
    return {
        "selected_days": days,
        "duration_reason": reason,
    }


async def safety_screening_node(state: DietAgentState) -> Dict[str, Any]:
    """Run deterministic allergy, medical-condition, and drug-food interaction checks."""
    profile = state["profile"]
    rx = state.get("prescription") or {}
    flags = evaluate_medical_risks(
        conditions=profile.get("health_conditions", []),
        allergies=profile.get("allergies", []),
        medications=rx.get("medications", []),
        diagnosis=rx.get("diagnosis", ""),
    )
    return {"risk_flags": flags}


async def generate_schedule_node(state: DietAgentState) -> Dict[str, Any]:
    """Build the full multi-day meal plan using verified nutrition and safety constraints."""
    plan_data = generate_diet_plan_data(
        profile=state["profile"],
        prescription=state.get("prescription"),
        duration_days=state["selected_days"],
        db_foods=state.get("db_foods", []),
    )
    req = (state.get("user_requirement") or "").strip()
    summary = (
        f"Prepared a {state['selected_days']}-day {plan_data['dietary_preference']} plan"
        + (f" focused on: {req}." if req else " tailored to your health profile.")
    )
    plan_data["user_requirement"] = req
    plan_data["duration_mode"] = state.get("duration_mode", "custom")
    plan_data["duration_reason"] = state["duration_reason"]
    plan_data["agent_summary"] = summary
    return {
        "agent_summary": summary,
        "plan_data": plan_data,
    }


def build_diet_agent_graph():
    """Compile the LangGraph Diet Agent workflow."""
    graph = StateGraph(DietAgentState)
    graph.add_node("analyze_requirement", analyze_requirement_node)
    graph.add_node("safety_screening", safety_screening_node)
    graph.add_node("generate_schedule", generate_schedule_node)

    graph.add_edge(START, "analyze_requirement")
    graph.add_edge("analyze_requirement", "safety_screening")
    graph.add_edge("safety_screening", "generate_schedule")
    graph.add_edge("generate_schedule", END)
    return graph.compile()


diet_agent_graph = build_diet_agent_graph()
