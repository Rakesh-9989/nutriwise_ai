from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.services.diet_planner import MEDICAL_DISCLAIMER, evaluate_medical_risks


def _find_matching_foods(question: str, db_foods: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Find foods from MongoDB mentioned in the user's question."""
    q_low = question.lower()
    matches = []
    for food in db_foods:
        fname = (food.get("food_name") or "").strip()
        if fname and fname.lower() in q_low:
            matches.append(food)
    return matches[:3]


def _rule_based_chat_reply(
    question: str,
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    db_foods: List[Dict[str, Any]],
) -> tuple[str, List[str]]:
    """Answer user nutrition/diet doubts safely using their MongoDB health & prescription context."""
    q_low = question.lower()
    allergies = [a for a in profile.get("allergies", []) if a]
    avoided = [f for f in profile.get("avoided_foods", []) if f]
    conditions = [c for c in profile.get("health_conditions", []) if c]
    pref = profile.get("dietary_preference", "Vegetarian")

    rx_diag = (prescription or {}).get("diagnosis", "")
    rx_meds = (prescription or {}).get("medications", [])
    rx_restrictions = (prescription or {}).get("dietary_restrictions", [])

    safety_flags: List[str] = []
    sections: List[str] = []

    # 1. Medication safety check (never advise stopping or changing medicines)
    if any(
        w in q_low
        for w in ("stop medicine", "stop tablet", "stop medication", "replace medicine", "dosage", "dose", "skip tablet")
    ) or any(m.lower() in q_low for m in rx_meds if m):
        safety_flags.append("Medication guidance requires your prescribing doctor.")
        sections.append(
            "Never stop, skip, or change your prescribed medicines based on a diet plan. "
            "Always confirm medication timing and food interactions with your doctor."
        )

    # 2. Allergy / avoided food conflict check
    matched_allergies = [a for a in allergies if a.lower() in q_low]
    matched_avoided = [f for f in avoided if f.lower() in q_low]
    if matched_allergies or matched_avoided:
        conflict_items = matched_allergies + matched_avoided
        safety_flags.append(f"Conflict with your recorded profile: {', '.join(conflict_items)}")
        sections.append(
            f"Safety Warning: Your profile lists {', '.join(conflict_items)} under allergies or avoided foods. "
            "You should avoid eating this item and choose a safe alternative."
        )

    # 3. Direct MongoDB food lookup
    food_matches = _find_matching_foods(question, db_foods)
    for food in food_matches:
        nut = food.get("nutrition_per_100g", {})
        f_allergens = [a for a in food.get("allergens", []) if a]
        conflict = [a for a in f_allergens if a.lower() in [x.lower() for x in allergies]]
        if conflict:
            safety_flags.append(f"{food['food_name']} contains allergen: {', '.join(conflict)}")
            sections.append(
                f"{food['food_name']} contains {', '.join(conflict)}, which conflicts with your recorded allergies."
            )
        else:
            sections.append(
                f"{food['food_name']} ({food.get('food_category', 'Food')}) per 100g: "
                f"{nut.get('calories', '-')} kcal, {nut.get('protein', '-')}g protein, "
                f"{nut.get('carbohydrates', '-')}g carbs, {nut.get('fats', '-')}g fats, "
                f"{nut.get('fiber', '-')}g fiber."
            )

    # 4. Topic-based grounded answers
    if any(w in q_low for w in ("water", "hydrate", "hydration", "fluid")):
        if latest_plan and latest_plan.get("water_intake_guidance"):
            sections.append(f"Hydration Guidance: {latest_plan['water_intake_guidance']}")
        else:
            sections.append(
                "Hydration Guidance: Aim for 2.0–2.5 liters (8–10 glasses) of water daily spread evenly, "
                "unless you have a kidney/heart fluid restriction from your doctor."
            )

    if any(w in q_low for w in ("avoid", "restrict", "limit", "cannot eat", "not eat")):
        avoid_list = (
            [f"Allergies: {', '.join(allergies)}"] if allergies else []
        ) + (
            [f"Avoided foods: {', '.join(avoided)}"] if avoided else []
        ) + (
            [f"Prescription limits: {', '.join(rx_restrictions)}"] if rx_restrictions else []
        )
        if avoid_list:
            sections.append("Based on your profile & prescription, limit or avoid: " + " | ".join(avoid_list) + ".")
        else:
            sections.append(
                "In general, limit sugary drinks, refined sweets, deep-fried foods, and excess sodium. "
                "Update your Health Information form with any allergies or restrictions for tailored filtering."
            )

    if any(w in q_low for w in ("snack", "evening", "hungry", "breakfast", "lunch", "dinner", "meal", "eat")):
        if latest_plan and latest_plan.get("schedule"):
            day1 = latest_plan["schedule"][0]
            sections.append(
                f"From your {latest_plan['duration_days']}-day {pref} plan (Day 1 sample): "
                f"Breakfast: {day1['breakfast']['food_name']}; "
                f"Lunch: {day1['lunch']['food_name']}; "
                f"Dinner: {day1['dinner']['food_name']}; "
                f"Snack: {day1['snack']['food_name']}."
            )
        else:
            sections.append(
                f"For a {pref} preference, balanced choices include oats porridge or moong dal chilla for breakfast, "
                "dal with whole-grain roti and vegetables for lunch, vegetable khichdi or soup for dinner, "
                "and roasted makhana or fresh guava for snacks."
            )

    if any(w in q_low for w in ("diabetes", "sugar", "bp", "pressure", "hypertension", "cholesterol", "thyroid", "pcos", "kidney")):
        risks = evaluate_medical_risks(conditions, allergies, rx_meds, rx_diag)
        if risks:
            safety_flags.extend(risks)
        sections.append(
            "For medical conditions, focus on high-fiber whole foods, steady meal timings, and controlled portions, "
            "and have a registered dietitian or physician review condition-specific targets."
        )

    if not sections:
        context_bits = [f"Dietary Preference: {pref}"]
        if conditions:
            context_bits.append(f"Conditions: {', '.join(conditions)}")
        if allergies:
            context_bits.append(f"Allergies: {', '.join(allergies)}")
        if rx_diag:
            context_bits.append(f"Confirmed Rx: {rx_diag}")
        sections.append(
            "Here is what I have on file for you (" + "; ".join(context_bits) + "). "
            "You can ask me about specific foods, allergies, meal ideas, hydration, or prescription dietary limits!"
        )

    sections.append(f"Note: {MEDICAL_DISCLAIMER}")
    return "\n\n".join(sections), list(dict.fromkeys(safety_flags))


async def answer_user_doubt(
    question: str,
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    db_foods: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Answer a user's nutrition/diet doubt safely, using ChatOpenAI when configured."""
    fallback_reply, safety_flags = _rule_based_chat_reply(
        question, profile, prescription, latest_plan, db_foods
    )

    if not settings.OPENAI_API_KEY:
        return {"reply": fallback_reply, "safety_flags": safety_flags}

    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2, api_key=settings.OPENAI_API_KEY)
        system_context = (
            "You are NutriWise AI Nutrition Doubt Assistant. Answer concisely and helpfully.\n"
            "Rules:\n"
            "1. Never diagnose diseases or advise stopping/changing prescribed medicines.\n"
            "2. Always respect user allergies, avoided foods, and dietary preference.\n"
            "3. Remind the user to consult a doctor/dietitian for medical risks.\n"
            f"User Health Profile: {profile}\n"
            f"Confirmed Prescription: {prescription or 'None'}\n"
            f"Safety Flags Already Detected: {safety_flags}\n"
            f"User Question: {question}"
        )
        ai_msg = await llm.ainvoke(system_context)
        text = getattr(ai_msg, "content", "") or fallback_reply
        return {"reply": str(text).strip(), "safety_flags": safety_flags}
    except Exception:
        return {"reply": fallback_reply, "safety_flags": safety_flags}
