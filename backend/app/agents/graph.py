import hashlib
import logging
from typing import Dict, List
from langgraph.graph import StateGraph, START, END
from app.core.config import settings
from app.agents.state import NutritionState
from app.agents.nodes import (
    retrieve_profile,
    retrieve_foods,
    analyze_nutrition,
    safety_check,
)

logger = logging.getLogger(__name__)


def _evaluate_food_suitability(food: dict, profile: dict) -> tuple[str, float, str]:
    """Score a food item and classify as 'include' or 'limit' using profile rules."""
    name = (food.get("food_name") or "").lower()
    category = (food.get("food_category") or "").lower()
    nut = food.get("nutrition_per_100g", {})
    calories = float(nut.get("calories") or 0)
    fiber = float(nut.get("fiber") or 0)
    protein = float(nut.get("protein") or 0)
    fats = float(nut.get("fats") or 0)
    carbs = float(nut.get("carbohydrates") or 0)

    pref = (profile.get("dietary_preference") or "Vegetarian").lower()
    avoided = [f.strip().lower() for f in profile.get("avoided_foods", []) if f.strip()]
    conditions = " ".join(c.lower() for c in profile.get("health_conditions", []))

    # Explicit user avoided food
    if any(term in name for term in avoided):
        return "limit", 0.15, "Matches foods listed to avoid in your health profile."

    # Dietary preference mismatch
    if pref in ("vegetarian", "vegan") and category == "proteins" and any(
        w in name for w in ("chicken", "salmon", "fish", "egg", "meat")
    ):
        return "limit", 0.2, f"Excluded from {pref.title()} dietary preference."
    if pref == "vegan" and category == "dairy & alternatives" and any(
        w in name for w in ("yogurt", "paneer", "milk", "cheese")
    ):
        return "limit", 0.2, "Dairy item excluded for Vegan preference."

    score = 0.72
    reasons = []

    if fiber >= 5:
        score += 0.12
        reasons.append("rich in dietary fiber")
    if protein >= 12:
        score += 0.08
        reasons.append("good protein source")

    if any(k in conditions for k in ("diabet", "sugar", "glucose")):
        if fiber >= 3 and carbs <= 65:
            score += 0.12
            reasons.append("balanced fiber-to-carb ratio for blood sugar")
        elif calories > 500 or (carbs > 65 and fiber < 3):
            return "limit", 0.38, "High calorie/carbohydrate density—consume in small portions for diabetes care."

    if any(k in conditions for k in ("cholesterol", "heart", "hypertension", "bp")):
        if fats > 25:
            return "limit", 0.40, "Higher fat content—limit portion size for heart/cholesterol goals."
        if fiber >= 3 or "walnut" in name or "salmon" in name or "oats" in name:
            score += 0.13
            reasons.append("supports heart-healthy lipid balance and fiber intake")

    if any(k in conditions for k in ("kidney", "renal")):
        if any(w in name for w in ("banana", "tomato", "spinach", "rajma", "peanut", "potato")):
            return "limit", 0.42, "Higher potassium/phosphorus density—moderate portion with kidney care."
        if any(w in name for w in ("apple", "bell pepper", "bottle gourd", "cucumber", "poha")):
            score += 0.16
            reasons.append("kidney-friendly lower-potassium produce/grain option")

    if any(k in conditions for k in ("uric", "gout")):
        if any(w in name for w in ("salmon", "fish", "rajma", "chickpea", "spinach", "chicken")):
            return "limit", 0.40, "Moderate-to-high purine food—limit servings for uric acid/gout control."
        if any(w in name for w in ("apple", "blueberries", "bell pepper", "cucumber", "yogurt", "oats")):
            score += 0.16
            reasons.append("low-purine food supporting healthy uric acid clearance")

    if any(k in conditions for k in ("liver", "jaundice", "fatty")):
        if fats > 20 or "paneer" in name or "peanut butter" in name:
            return "limit", 0.39, "Higher fat load—keep minimal for liver recovery."
        if any(w in name for w in ("papaya", "bottle gourd", "oats", "broccoli", "moong", "carrot")):
            score += 0.16
            reasons.append("gentle, antioxidant-rich liver-supportive choice")

    if any(k in conditions for k in ("asthma", "sinus", "breath", "respirat", "lung")):
        if any(w in name for w in ("orange", "guava", "bell pepper", "broccoli", "blueberries", "pomegranate")):
            score += 0.16
            reasons.append("vitamin-C and antioxidant rich for airway support")

    if any(k in conditions for k in ("arthritis", "joint", "bone", "osteopor", "pain")):
        if any(w in name for w in ("ragi", "walnuts", "salmon", "yogurt", "spinach", "flax", "chia", "broccoli")):
            score += 0.16
            reasons.append("supports bone density and joint inflammation balance")

    if any(k in conditions for k in ("migraine", "headache", "stress", "insomnia", "sleep")):
        if any(w in name for w in ("almonds", "spinach", "oats", "quinoa", "banana", "pumpkin")):
            score += 0.14
            reasons.append("magnesium-rich whole food helping calm nervous strain")

    if any(k in conditions for k in ("hair", "alopecia", "anemi", "iron", "fatigue")):
        if any(w in name for w in ("spinach", "egg", "salmon", "almonds", "chia", "ragi", "pomegranate", "rajma")):
            score += 0.15
            reasons.append("provides protein, iron, or micronutrients supporting hair & vitality")

    if any(k in conditions for k in ("hiv", "aids", "immun", "infect", "fever", "typhoid", "dengue")):
        if any(w in name for w in ("broccoli", "blueberries", "bell pepper", "orange", "pomegranate", "yogurt", "chicken", "moong", "egg")):
            score += 0.15
            reasons.append("provides immune-supporting protein, vitamins, or antioxidants")

    if any(k in conditions for k in ("acidity", "gastritis", "digestion", "gut", "bloating", "ulcer")):
        if any(w in name for w in ("orange", "tomato", "pepper")):
            return "limit", 0.44, "Acidic/spiced ingredient—avoid during active acidity or gastritis flare."
        if any(w in name for w in ("bottle gourd", "moong", "yogurt", "papaya", "oats", "cucumber")):
            score += 0.16
            reasons.append("gentle, soothing choice for gastric comfort")

    if "pcos" in conditions or "pcod" in conditions:
        if any(w in name for w in ("chickpea", "moong", "quinoa", "flax", "chia", "broccoli", "oats", "egg")):
            score += 0.15
            reasons.append("low-glycemic, hormone-friendly fiber and protein source")

    if any(k in conditions for k in ("weight gain", "underweight", "muscle")):
        if calories >= 250 or any(w in name for w in ("banana", "sweet potato", "paneer", "peanut butter", "almonds", "egg", "oats")):
            score += 0.15
            reasons.append("wholesome nutrient- and calorie-dense choice for healthy weight gain")

    if any(k in conditions for k in ("weight loss", "fat loss", "obese", "slim")):
        if calories > 500:
            return "limit", 0.43, "Calorie-dense food—measure small portions during weight loss."
        if calories <= 160 and (protein >= 2.5 or fiber >= 2.0):
            score += 0.14
            reasons.append("low-calorie, filling nutrition supporting steady fat loss")

    if "thyroid" in conditions and any(w in name for w in ("salmon", "egg", "walnuts", "oats", "quinoa", "brazil")):
        score += 0.15
        reasons.append("supplies selenium, protein, and balanced micronutrients")

    score = round(min(0.98, max(0.1, score)), 2)
    reason_text = (
        f"Recommended: {', '.join(reasons)}."
        if reasons
        else "Passed allergy, preference, and basic nutrition suitability checks."
    )
    return "include", score, reason_text


async def _enrich_reasons_with_ai(recommendations: List[dict], profile: dict) -> List[dict]:
    """Use ChatOpenAI to personalize recommendation explanations grounded in retrieved DB food metrics."""
    if not settings.OPENAI_API_KEY.strip() or not recommendations:
        return recommendations

    try:
        from langchain_openai import ChatOpenAI
        from pydantic import BaseModel

        class FoodReason(BaseModel):
            food_name: str
            reason: str

        class AiReasonBatch(BaseModel):
            items: List[FoodReason]

        top_slice = recommendations[:12]
        compact_foods = [
            {
                "food_name": r["food_name"],
                "category": r["food_category"],
                "action": r["action"],
                "nutrition_per_100g": r["nutrition_per_100g"],
            }
            for r in top_slice
        ]
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0.25,
            api_key=settings.OPENAI_API_KEY.strip(),
        )
        structured = llm.with_structured_output(AiReasonBatch)
        prompt = (
            "Write a concise 1-sentence personalized explanation for each food below based ONLY on its actual "
            "nutrition_per_100g values and the user's profile. Respect action ('include' vs 'limit') strictly.\n"
            f"Profile: preference={profile.get('dietary_preference', 'Vegetarian')}, "
            f"conditions={profile.get('health_conditions', [])}, allergies={profile.get('allergies', [])}\n"
            f"Foods: {compact_foods}"
        )
        batch = await structured.ainvoke(prompt)
        reason_map: Dict[str, str] = {
            item.food_name.strip().lower(): item.reason.strip()
            for item in (batch.items or [])
            if item.food_name.strip() and item.reason.strip()
        }
        for rec in top_slice:
            ai_reason = reason_map.get(rec["food_name"].strip().lower())
            if ai_reason:
                rec["reason"] = ai_reason
    except Exception as exc:
        logger.warning("OpenAI food recommendation explanation failed (%s); kept rule reasons.", type(exc).__name__)
    return recommendations


def rank_recommendations(state):
    """Rank eligible foods with deterministic suitability scores and include/limit classification."""
    eligible = state.get("eligible_foods", [])
    profile = state.get("profile", {})
    recommendations = []
    for food in eligible:
        action, score, reason = _evaluate_food_suitability(food, profile)
        recommendations.append(
            {
                "food_id": food["_id"],
                "food_name": food["food_name"],
                "food_category": food.get("food_category", "General"),
                "nutrition_per_100g": food.get("nutrition_per_100g", {}),
                "action": action,
                "suitability_score": score,
                "reason": reason,
            }
        )
    uid = str(state.get("user_id") or profile.get("user_id") or "")
    cond_key = ",".join(sorted(str(c).lower() for c in profile.get("health_conditions", [])))
    recommendations.sort(
        key=lambda r: (
            r["suitability_score"],
            int(
                hashlib.sha256(f"{uid}:{cond_key}:{r['food_name']}".encode("utf-8")).hexdigest()[:8],
                16,
            ),
        ),
        reverse=True,
    )
    return {"recommendations": recommendations}


async def explain_recommendations(state):
    """Enrich ranked safe food recommendations with AI explanations when OPENAI_API_KEY is set."""
    recommendations = [dict(r) for r in state.get("recommendations", [])]
    profile = state.get("profile", {})
    enriched = await _enrich_reasons_with_ai(recommendations, profile)
    return {"recommendations": enriched}


def build_graph():
    """Compile the LangGraph recommendation workflow."""
    graph = StateGraph(NutritionState)

    graph.add_node("profile", retrieve_profile)
    graph.add_node("foods", retrieve_foods)
    graph.add_node("analysis", analyze_nutrition)
    graph.add_node("safety", safety_check)
    graph.add_node("recommendations", rank_recommendations)
    graph.add_node("explain", explain_recommendations)

    graph.add_edge(START, "profile")
    graph.add_edge("profile", "foods")
    graph.add_edge("foods", "analysis")
    graph.add_edge("analysis", "safety")
    graph.add_edge("safety", "recommendations")
    graph.add_edge("recommendations", "explain")
    graph.add_edge("explain", END)

    return graph.compile()


nutrition_graph = build_graph()
