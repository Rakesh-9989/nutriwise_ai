from datetime import datetime, timezone
import logging
import re
from typing import Any, Dict, List, Optional, TypedDict
from langgraph.graph import END, START, StateGraph
from app.core.config import settings
from app.services.diet_planner import (
    _normalize_list,
    build_single_day_meals,
    compute_profile_variation_seed,
    evaluate_medical_risks,
    extract_profile_goal_tags,
    generate_diet_plan_data,
    is_text_safe_for_profile,
    score_meal_for_profile,
)

logger = logging.getLogger(__name__)


class DietAgentState(TypedDict):
    """State passed across nodes in the LangGraph diet-planning agent."""

    profile: Dict[str, Any]
    prescription: Optional[Dict[str, Any]]
    db_foods: List[Dict[str, Any]]
    duration_mode: str
    requested_days: Optional[int]
    user_requirement: str
    plan_variant: int
    avoid_repeat_names: List[str]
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


def _build_excluded_terms(profile: Dict[str, Any], prescription: Optional[Dict[str, Any]]) -> List[str]:
    allergies = profile.get("allergies", [])
    avoided = profile.get("avoided_foods", [])
    excluded = _normalize_list(allergies + avoided)
    rx_restrictions = (prescription or {}).get("dietary_restrictions", [])
    restriction_text = " ".join(_normalize_list(rx_restrictions))
    if "no dairy" in restriction_text or "avoid milk" in restriction_text:
        excluded.extend(["paneer", "milk", "yogurt", "curd"])
    if "gluten" in restriction_text:
        excluded.extend(["wheat", "roti", "phulka", "toast", "upma"])
    return excluded


def _apply_ai_meals_with_safety(
    target_day: Dict[str, Any],
    ai_meals: Any,
    dietary_preference: str,
    excluded_terms: List[str],
    previous_day: Optional[Dict[str, Any]] = None,
) -> bool:
    """Overlay AI-generated meal slots onto target_day only if every slot passes safety & variety checks."""
    changed = False
    for slot in ("breakfast", "lunch", "dinner", "snack"):
        candidate = getattr(ai_meals, slot, None)
        if candidate is None:
            continue
        food_name = (getattr(candidate, "food_name", "") or "").strip()
        quantity = (getattr(candidate, "quantity", "") or "").strip()
        nutrition = (getattr(candidate, "nutrition", "") or "").strip()
        if not food_name or not quantity or not nutrition:
            continue
        if not is_text_safe_for_profile(food_name, dietary_preference, excluded_terms):
            continue
        if previous_day and previous_day.get(slot):
            prev_name = (previous_day[slot].get("food_name") or "").strip().lower()
            if prev_name and food_name.lower() == prev_name:
                continue
        target_day[slot] = {
            "food_name": food_name,
            "quantity": quantity,
            "nutrition": nutrition,
        }
        changed = True
    return changed


async def _try_llm_diet_foods(
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    db_foods: List[Dict[str, Any]],
    selected_days: int,
    user_requirement: str,
    plan_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Use ChatOpenAI structured output to generate Day 1 result meals & recommended foods when configured."""
    if not settings.OPENAI_API_KEY.strip():
        plan_data["ai_generated"] = False
        plan_data["generation_source"] = "rule_based_fallback"
        return plan_data

    try:
        from langchain_openai import ChatOpenAI
        from pydantic import BaseModel, Field

        class AiMealSlot(BaseModel):
            food_name: str = Field(description="Specific whole-food meal dish name")
            quantity: str = Field(description="Practical serving size with grams or household cups/pieces")
            nutrition: str = Field(
                description="Estimated nutrition summary formatted like '320 kcal | 14g protein | 45g carbs | 8g fats | 7g fiber'"
            )

        class AiDailyDietFoods(BaseModel):
            breakfast: AiMealSlot
            lunch: AiMealSlot
            dinner: AiMealSlot
            snack: AiMealSlot
            recommended_foods: List[str] = Field(default_factory=list, max_length=10)
            foods_to_limit: List[str] = Field(default_factory=list, max_length=8)
            water_intake_guidance: str = ""
            agent_summary: str = ""

        pref = profile.get("dietary_preference", "Vegetarian")
        excluded_terms = _build_excluded_terms(profile, prescription)
        safe_db_foods = [
            f"{f.get('food_name')} ({f.get('food_category', 'Food')}: {f.get('nutrition_per_100g', {})})"
            for f in db_foods[:25]
            if is_text_safe_for_profile(
                f"{f.get('food_name', '')} {' '.join(f.get('allergens', []))}",
                pref,
                excluded_terms,
            )
        ]

        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0.35,
            api_key=settings.OPENAI_API_KEY.strip(),
        )
        structured = llm.with_structured_output(AiDailyDietFoods)
        prompt = (
            "You are the NutriWise clinical nutrition planning assistant. Generate personalized, culturally balanced Day 1 meals "
            "and recommended foods strictly tailored to this user's health profile.\n"
            "Safety & Personalization Rules:\n"
            "1. Strictly follow Dietary Preference (Vegetarian = no meat/fish/eggs; Vegan = no animal/dairy products; Eggetarian = veg + eggs; Non-Vegetarian = include lean poultry/fish/eggs as well as wholesome sides).\n"
            "2. Strictly exclude ALL recorded Allergies, Avoided Foods, and Prescription Restrictions.\n"
            "3. Never diagnose or suggest stopping/changing any prescribed medication.\n"
            "4. Tailor ingredients and nutrients specifically to Health Conditions, Concerns, and User Goal.\n\n"
            f"Profile: age={profile.get('age')}, gender={profile.get('gender')}, preference={pref}, "
            f"conditions={profile.get('health_conditions', [])}, allergies={profile.get('allergies', [])}, "
            f"avoided_foods={profile.get('avoided_foods', [])}, concerns={profile.get('health_concerns', '')}, "
            f"calorie_goal={profile.get('calorie_goal')}, notes={profile.get('other_notes', '')}\n"
            f"Confirmed Prescription: diagnosis={(prescription or {}).get('diagnosis', '')}, "
            f"medications={(prescription or {}).get('medications', [])}, "
            f"restrictions={(prescription or {}).get('dietary_restrictions', [])}\n"
            f"Plan Duration: {selected_days} days | User Requirement: {user_requirement or 'Balanced personalized diet'}\n"
            f"Verified Safe Food Database Items: {safe_db_foods or 'Use whole unprocessed staples'}"
        )
        ai_out = await structured.ainvoke(prompt)

        day_one = plan_data["schedule"][0]
        meals_applied = _apply_ai_meals_with_safety(
            day_one,
            ai_out,
            dietary_preference=pref,
            excluded_terms=excluded_terms,
        )

        safe_rec_foods = [
            item.strip()
            for item in (ai_out.recommended_foods or [])
            if item.strip() and is_text_safe_for_profile(item, pref, excluded_terms)
        ]
        if safe_rec_foods:
            plan_data["recommended_foods"] = safe_rec_foods[:8]

        extra_limits = [x.strip() for x in (ai_out.foods_to_limit or []) if x.strip()]
        if extra_limits:
            plan_data["foods_to_limit"] = list(
                dict.fromkeys(
                    [f"Allergen: {a}" for a in profile.get("allergies", [])]
                    + [f"Avoided: {f}" for f in profile.get("avoided_foods", [])]
                    + list((prescription or {}).get("dietary_restrictions", []))
                    + extra_limits
                )
            )

        if (ai_out.water_intake_guidance or "").strip():
            cond_text = " ".join(
                _normalize_list(profile.get("health_conditions", []))
                + [str((prescription or {}).get("diagnosis") or "").lower()]
            )
            if "kidney" not in cond_text and "renal" not in cond_text:
                plan_data["water_intake_guidance"] = ai_out.water_intake_guidance.strip()

        if (ai_out.agent_summary or "").strip():
            plan_data["agent_summary"] = ai_out.agent_summary.strip()

        plan_data["ai_generated"] = bool(meals_applied or safe_rec_foods)
        plan_data["generation_source"] = "openai_llm" if plan_data["ai_generated"] else "rule_based_fallback"
        return plan_data
    except Exception as exc:
        logger.warning("OpenAI diet plan generation failed (%s); using deterministic fallback.", type(exc).__name__)
        plan_data["ai_generated"] = False
        plan_data["generation_source"] = "rule_based_fallback"
        return plan_data


async def generate_schedule_node(state: DietAgentState) -> Dict[str, Any]:
    """Build the full multi-day meal plan using verified nutrition and safety constraints."""
    req = (state.get("user_requirement") or "").strip()
    plan_variant = int(state.get("plan_variant") or 0)
    plan_data = generate_diet_plan_data(
        profile=state["profile"],
        prescription=state.get("prescription"),
        duration_days=state["selected_days"],
        db_foods=state.get("db_foods", []),
        user_requirement=req,
        plan_variant=plan_variant,
        avoid_repeat_names=state.get("avoid_repeat_names") or [],
    )
    summary = (
        f"Prepared a {state['selected_days']}-day {plan_data['dietary_preference']} plan"
        + (f" focused on: {req}." if req else " tailored to your health profile.")
    )
    plan_data["user_requirement"] = req
    plan_data["duration_mode"] = state.get("duration_mode", "custom")
    plan_data["duration_reason"] = state["duration_reason"]
    plan_data["agent_summary"] = summary
    plan_data["plan_variant"] = plan_variant

    plan_data = await _try_llm_diet_foods(
        profile=state["profile"],
        prescription=state.get("prescription"),
        db_foods=state.get("db_foods", []),
        selected_days=state["selected_days"],
        user_requirement=req,
        plan_data=plan_data,
    )
    return {
        "agent_summary": plan_data["agent_summary"],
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


def _score_meal_for_adaptation(meal: Dict[str, Any], reason_low: str) -> int:
    """Rank safe meals according to why the user did not follow their diet plan."""
    tags = set(meal.get("tags", []))
    name = meal.get("food_name", "").lower()
    score = 0

    if any(k in reason_low for k in ("heavy", "outside", "fried", "party", "restaurant", "overeating")):
        if "low_fat" in tags or "digestive" in tags or "high_fiber" in tags:
            score += 4
        if any(w in name for w in ("khichdi", "soup", "salad", "idli", "oats")):
            score += 3
    elif any(k in reason_low for k in ("busy", "skip", "skipped", "time", "travel", "work")):
        if any(w in name for w in ("oats", "poha", "egg", "makhana", "chana", "apple", "guava", "salad")):
            score += 4
    elif any(k in reason_low for k in ("acidity", "stomach", "unwell", "sick", "nausea", "bloating")):
        if "digestive" in tags or "low_fat" in tags:
            score += 4
        if any(w in name for w in ("khichdi", "idli", "soup", "ragi", "lauki")):
            score += 3
    else:
        if "high_fiber" in tags or "low_fat" in tags or "diabetes" in tags:
            score += 2
    return score


def adapt_plan_on_checkin(
    plan_doc: Dict[str, Any],
    day_number: int,
    followed: bool,
    reason: str = "",
) -> Dict[str, Any]:
    """Record daily check-in and generate the next day (or adapt upcoming days) via AI Agent."""
    schedule: List[Dict[str, Any]] = [dict(item) for item in plan_doc.get("schedule", [])]
    target_idx = next((i for i, d in enumerate(schedule) if d.get("day") == day_number), None)
    if target_idx is None:
        raise ValueError(f"Day {day_number} was not found in this diet plan.")

    now_iso = datetime.now(timezone.utc).isoformat()
    clean_reason = reason.strip()

    schedule[target_idx]["checkin_status"] = "followed" if followed else "not_followed"
    schedule[target_idx]["checkin_note"] = clean_reason
    schedule[target_idx]["checked_in_at"] = now_iso

    pref = plan_doc.get("dietary_preference", "Vegetarian")
    excluded = _normalize_list(
        plan_doc.get("allergies", []) + plan_doc.get("avoided_foods", [])
    )
    total_duration = int(plan_doc.get("duration_days") or len(schedule))
    reason_low = clean_reason.lower()

    goal_tags = extract_profile_goal_tags(
        plan_doc,
        {"diagnosis": plan_doc.get("confirmed_prescription_diagnosis", "")},
        plan_doc.get("user_requirement", ""),
    )
    variation_seed = compute_profile_variation_seed(
        plan_doc,
        plan_doc.get("user_requirement", ""),
        int(plan_doc.get("plan_variant") or 0),
    )

    def _combined_scorer(meal: Dict[str, Any]) -> int:
        base = score_meal_for_profile(meal, pref, goal_tags)
        if not followed:
            base += _score_meal_for_adaptation(meal, reason_low) * 2
        return base

    scorer = _combined_scorer
    has_next_already = (target_idx + 1) < len(schedule)

    if not has_next_already and len(schedule) < total_duration:
        next_day_num = len(schedule) + 1
        next_entry = build_single_day_meals(
            day_number=next_day_num,
            dietary_preference=pref,
            excluded_terms=excluded,
            previous_day=schedule[target_idx],
            scorer=scorer,
            variation_seed=variation_seed,
        )
        if followed:
            next_entry["adapted"] = False
            next_entry["adaptation_note"] = (
                f"Generated Day {next_day_num} following your completed Day {day_number} plan."
            )
            adaptation_message = (
                f"Great job following Day {day_number}! AI Agent generated Day {next_day_num} of {total_duration}."
            )
        else:
            next_entry["adapted"] = True
            next_entry["adaptation_note"] = (
                f"AI-adapted Day {next_day_num} after Day {day_number} was not followed"
                + (f" ({clean_reason})" if clean_reason else "")
            )
            adaptation_message = (
                f"Day {day_number} marked as not followed. AI Agent generated an adapted Day {next_day_num}"
                + (f" for '{clean_reason}'" if clean_reason else "")
                + " while keeping your allergies and medical safety rules intact."
            )
        schedule.append(next_entry)
    elif followed:
        adaptation_message = (
            f"Day {day_number} marked as followed! Plan stays on track."
        )
    else:
        adapted_days = 0
        for idx in range(target_idx + 1, len(schedule)):
            existing = schedule[idx]
            if existing.get("checkin_status") == "followed":
                continue
            rebuilt = build_single_day_meals(
                day_number=existing["day"],
                dietary_preference=pref,
                excluded_terms=excluded,
                previous_day=existing,
                scorer=scorer,
                variation_seed=variation_seed,
            )
            rebuilt["adapted"] = True
            rebuilt["adaptation_note"] = (
                f"Adapted after Day {day_number} check-in"
                + (f" ({clean_reason})" if clean_reason else "")
            )
            schedule[idx] = rebuilt
            adapted_days += 1

        if adapted_days > 0:
            adaptation_message = (
                f"Day {day_number} marked as not followed. AI Agent adapted {adapted_days} upcoming day(s)"
                + (f" for '{clean_reason}'" if clean_reason else "")
                + " while keeping your allergy and safety rules intact."
            )
        else:
            adaptation_message = (
                f"Day {day_number} marked as not followed. All {total_duration} days are complete."
            )

    followed_count = sum(1 for d in schedule if d.get("checkin_status") == "followed")
    missed_count = sum(1 for d in schedule if d.get("checkin_status") == "not_followed")

    adherence_summary = {
        "total_target_days": total_duration,
        "generated_days": len(schedule),
        "followed_days": followed_count,
        "missed_days": missed_count,
        "pending_days": max(0, total_duration - followed_count - missed_count),
        "adherence_percent": round((followed_count / total_duration) * 100) if total_duration else 0,
        "last_agent_message": adaptation_message,
    }

    return {
        "schedule": schedule,
        "adherence_summary": adherence_summary,
        "adaptation_message": adaptation_message,
    }


async def adapt_plan_on_checkin_async(
    plan_doc: Dict[str, Any],
    day_number: int,
    followed: bool,
    reason: str = "",
) -> Dict[str, Any]:
    """Record daily check-in and use AI (when configured) to personalize the newly generated/adapted next day."""
    result = adapt_plan_on_checkin(plan_doc, day_number, followed, reason)
    if not settings.OPENAI_API_KEY.strip():
        return result

    schedule = result["schedule"]
    target_idx = next((i for i, d in enumerate(schedule) if d.get("day") == day_number), None)
    if target_idx is None or (target_idx + 1) >= len(schedule):
        return result

    next_entry = schedule[target_idx + 1]
    if next_entry.get("checkin_status") == "followed":
        return result

    try:
        from langchain_openai import ChatOpenAI
        from pydantic import BaseModel

        class AiMealSlot(BaseModel):
            food_name: str
            quantity: str
            nutrition: str

        class AiNextDayMeals(BaseModel):
            breakfast: AiMealSlot
            lunch: AiMealSlot
            dinner: AiMealSlot
            snack: AiMealSlot

        pref = plan_doc.get("dietary_preference", "Vegetarian")
        excluded = _normalize_list(
            plan_doc.get("allergies", []) + plan_doc.get("avoided_foods", [])
        )
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0.4,
            api_key=settings.OPENAI_API_KEY.strip(),
        )
        structured = llm.with_structured_output(AiNextDayMeals)
        prev_day = schedule[target_idx]
        prev_meals_summary = {
            s: prev_day[s]["food_name"] for s in ("breakfast", "lunch", "dinner", "snack")
        }
        checkin_status_text = (
            "Followed previous day plan"
            if followed
            else f"Did NOT follow ({reason or 'unspecified'})"
        )
        prompt = (
            f"Generate distinct Day {next_entry['day']} meals for a NutriWise user.\n"
            f"Previous Day {day_number} meals (DO NOT repeat these): {prev_meals_summary}\n"
            f"Daily Check-in Status: {checkin_status_text}\n"
            f"Dietary Preference: {pref}\n"
            f"Health Conditions: {plan_doc.get('health_conditions', [])}\n"
            f"Excluded Allergens/Avoided Foods: {excluded}\n"
            f"Prescription Diagnosis: {plan_doc.get('confirmed_prescription_diagnosis', '')}"
        )
        ai_next = await structured.ainvoke(prompt)
        _apply_ai_meals_with_safety(
            next_entry,
            ai_next,
            dietary_preference=pref,
            excluded_terms=excluded,
            previous_day=prev_day,
        )
    except Exception as exc:
        logger.warning("OpenAI next-day adaptation failed (%s); kept rule-based meal.", type(exc).__name__)

    return result
