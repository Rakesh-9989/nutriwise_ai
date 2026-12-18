from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.services.diet_planner import MEDICAL_DISCLAIMER, MEAL_CATALOG, evaluate_medical_risks


def _find_matching_foods(question: str, db_foods: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Find foods from MongoDB mentioned in the user's question."""
    q_low = question.lower()
    matches = []
    for food in db_foods:
        fname = (food.get("food_name") or "").strip()
        if fname and fname.lower() in q_low:
            matches.append(food)
    return matches[:3]


def _find_matching_catalog_meals(question: str, pref: str) -> List[Dict[str, Any]]:
    """Find curated meals matching words in the user's question."""
    q_words = [w.strip("?,.") for w in question.lower().split() if len(w.strip("?,.")) >= 4]
    hits: List[Dict[str, Any]] = []
    for slot_meals in MEAL_CATALOG.values():
        for meal in slot_meals:
            if pref not in meal["diet_types"]:
                continue
            hay = (meal["food_name"] + " " + " ".join(meal["ingredients"])).lower()
            if any(w in hay for w in q_words):
                hits.append(meal)
            if len(hits) >= 3:
                return hits
    return hits


def _rule_based_chat_reply(
    question: str,
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    db_foods: List[Dict[str, Any]],
) -> tuple[str, List[str]]:
    """Answer user nutrition/diet doubts directly using their MongoDB health & prescription context."""
    q_low = question.lower()
    allergies = [a for a in profile.get("allergies", []) if a]
    avoided = [f for f in profile.get("avoided_foods", []) if f]
    conditions = [c for c in profile.get("health_conditions", []) if c]
    cond_low = " ".join(c.lower() for c in conditions)
    pref = profile.get("dietary_preference", "Vegetarian")

    rx_diag = (prescription or {}).get("diagnosis", "")
    rx_meds = (prescription or {}).get("medications", [])
    rx_restrictions = (prescription or {}).get("dietary_restrictions", [])

    safety_flags: List[str] = []
    sections: List[str] = []

    # 1. Medication safety check
    if any(
        w in q_low
        for w in ("stop medicine", "stop tablet", "stop medication", "replace medicine", "dosage", "dose", "skip tablet")
    ) or any(m.lower() in q_low for m in rx_meds if m):
        safety_flags.append("Medication guidance requires your prescribing doctor.")
        sections.append(
            "**Medication Safety**\n"
            "- Never stop, skip, or change your prescribed medicines based on a diet plan.\n"
            "- Confirm exact timing and any food-drug interactions directly with your doctor."
        )

    # 2. Allergy / avoided food conflict check
    matched_allergies = [a for a in allergies if a.lower() in q_low]
    matched_avoided = [f for f in avoided if f.lower() in q_low]
    if matched_allergies or matched_avoided:
        conflict_items = matched_allergies + matched_avoided
        safety_flags.append(f"Conflict with your recorded profile: {', '.join(conflict_items)}")
        sections.append(
            f"**Allergy & Avoidance Alert**\n"
            f"- Your profile lists **{', '.join(conflict_items)}** under allergies or avoided foods.\n"
            "- Please avoid this item and pick a safe alternative from your plan."
        )

    # 3. Direct MongoDB food lookup
    food_matches = _find_matching_foods(question, db_foods)
    if food_matches:
        lines = ["**Nutrition Lookup (per 100g)**"]
        for food in food_matches:
            nut = food.get("nutrition_per_100g", {})
            f_allergens = [a for a in food.get("allergens", []) if a]
            conflict = [a for a in f_allergens if a.lower() in [x.lower() for x in allergies]]
            if conflict:
                safety_flags.append(f"{food['food_name']} contains allergen: {', '.join(conflict)}")
                lines.append(
                    f"- **{food['food_name']}**: Contains {', '.join(conflict)}, which conflicts with your recorded allergies."
                )
            else:
                lines.append(
                    f"- **{food['food_name']}** ({food.get('food_category', 'Food')}): "
                    f"{nut.get('calories', '-')} kcal | {nut.get('protein', '-')}g protein | "
                    f"{nut.get('carbohydrates', '-')}g carbs | {nut.get('fats', '-')}g fats | "
                    f"{nut.get('fiber', '-')}g fiber"
                )
        sections.append("\n".join(lines))

    # 4. Alcohol & recreational drinks
    if any(w in q_low for w in ("alcohol", "beer", "wine", "whiskey", "vodka", "rum", "gin", "liquor", "booze")):
        lines = [
            "**Alcohol Guidance — Best to Avoid or Strictly Limit**",
            "- It is generally best to **avoid alcohol** while following a personalized health and nutrition plan.",
            "- Alcohol adds empty calories, causes dehydration, disrupts sleep, and reduces absorption of key nutrients like **zinc, iron, folate, and B-vitamins**.",
        ]
        if "hair" in cond_low:
            lines.append(
                "- **For Hair Fall**: Poor hydration and reduced zinc, iron, and B-vitamin absorption from alcohol can worsen hair thinning and shedding."
            )
        if rx_meds or rx_diag:
            safety_flags.append("Alcohol can interact negatively with prescription medications.")
            lines.append(
                f"- **Prescription Caution**: You have recorded prescription details ({rx_diag or 'active medications'}). Alcohol can cause dangerous side effects with many medicines—consult your doctor."
            )
        if any(k in cond_low for k in ("diabetes", "liver", "bp", "hypertension", "heart", "kidney", "acidity", "gastritis")):
            safety_flags.append("Alcohol poses added risks for your recorded health condition.")
            lines.append(
                "- **Condition Warning**: With your recorded health conditions, alcohol can destabilize blood sugar, blood pressure, or liver/stomach health."
            )
        lines.append("- **Better Drink Alternatives**: Plain water, lemon-mint infused water, coconut water, or unsweetened herbal tea.")
        sections.append("\n".join(lines))

    # 5. Caffeine, soda, sugary beverages
    if any(w in q_low for w in ("coffee", "tea", "caffeine", "chai", "soda", "cola", "soft drink", "cold drink", "juice", "energy drink")):
        sections.append(
            "**Beverage Guidance**\n"
            "- **Avoid or limit sugary sodas, energy drinks, and packaged juices**, which spike blood sugar and add empty calories.\n"
            "- Plain tea or coffee in moderation (1–2 cups/day, low sugar) is usually fine unless you have acidity, insomnia, or high blood pressure; avoid taking tea/coffee right alongside iron-rich meals as tannins reduce iron absorption."
        )

    # 6. Hydration
    if any(w in q_low for w in ("water", "hydrate", "hydration", "fluid")):
        guidance = (
            latest_plan["water_intake_guidance"]
            if latest_plan and latest_plan.get("water_intake_guidance")
            else "Aim for 2.0–2.5 liters (8–10 glasses) of plain water spread evenly through the day, unless your doctor has given a fluid limit."
        )
        sections.append(f"**Daily Hydration Guidance**\n- {guidance}")

    # 7. Hair fall / skin / immunity / fatigue / anemia
    if any(w in q_low for w in ("hair", "skin", "fatigue", "tired", "weakness", "energy", "immunity", "anemia", "iron")):
        protein_hint = (
            "boiled eggs, grilled chicken, fish, spinach, moong dal, almonds, and pumpkin/chia seeds"
            if pref == "Non-Vegetarian"
            else "boiled eggs, moong dal, chickpeas, spinach, almonds, and chia/flax seeds"
            if pref == "Eggetarian"
            else "moong dal, chickpeas, rajma, spinach, tofu/paneer, almonds, walnuts, and chia/flax seeds"
        )
        sections.append(
            f"**Nutrition Support for Hair & Vitality ({pref})**\n"
            "- Hair follicles and energy levels rely heavily on **protein, iron, zinc, biotin, and omega-3 fatty acids**.\n"
            f"- **Helpful {pref} Foods**: {protein_hint}.\n"
            "- Stay well hydrated and avoid crash dieting or excess sugar/alcohol, which can worsen shedding and fatigue."
        )

    # 8. Foods to avoid / restrict
    if any(w in q_low for w in ("avoid", "restrict", "limit", "cannot eat", "not eat", "junk", "fried", "fast food", "sweet", "sugar")):
        items = []
        if allergies:
            items.append(f"- **Recorded Allergies**: {', '.join(allergies)}")
        if avoided:
            items.append(f"- **Foods You Avoid**: {', '.join(avoided)}")
        if rx_restrictions:
            items.append(f"- **Prescription Restrictions**: {', '.join(rx_restrictions)}")
        items.append("- **General Limits**: Sugary drinks, refined sweets, deep-fried snacks, alcohol, and excess sodium.")
        sections.append("**Foods to Limit or Avoid**\n" + "\n".join(items))

    # 9. Protein / carbs / weight / calories / timing doubts
    if any(w in q_low for w in ("protein", "muscle", "strength", "gym", "workout")):
        protein_opts = (
            "- **Chicken breast, fish, egg whites, lentils, chickpeas, and tofu**"
            if pref == "Non-Vegetarian"
            else "- **Egg whites, moong dal, chana, paneer/tofu, and quinoa**"
            if pref == "Eggetarian"
            else "- **Moong dal, rajma, chickpeas, tofu, quinoa, and roasted chana**"
        )
        sections.append(
            f"**Protein Guidance ({pref})**\n"
            "- Include a steady protein source at every main meal to support satiety, tissue repair, and hair/muscle health.\n"
            f"{protein_opts}"
        )

    if any(w in q_low for w in ("rice", "roti", "carb", "carbs", "calorie", "calories", "weight", "fat", "belly", "lose", "gain")):
        sections.append(
            "**Portion & Carbohydrate Balance**\n"
            "- Pair complex carbohydrates (brown rice, multigrain roti, millets, oats) with fiber-rich vegetables and protein to keep energy steady.\n"
            "- Keep dinner lighter and finish 2–3 hours before sleep when possible."
        )

    # 10. Meals / snacks / swaps
    if any(w in q_low for w in ("snack", "evening", "hungry", "breakfast", "lunch", "dinner", "meal", "eat", "swap", "alternative")):
        if latest_plan and latest_plan.get("schedule"):
            day1 = latest_plan["schedule"][0]
            sections.append(
                f"**From Your {latest_plan['duration_days']}-Day {pref} Plan (Day 1)**\n"
                f"- **Breakfast**: {day1['breakfast']['food_name']} ({day1['breakfast']['quantity']})\n"
                f"- **Lunch**: {day1['lunch']['food_name']} ({day1['lunch']['quantity']})\n"
                f"- **Dinner**: {day1['dinner']['food_name']} ({day1['dinner']['quantity']})\n"
                f"- **Snack**: {day1['snack']['food_name']} ({day1['snack']['quantity']})"
            )
        else:
            matched_meals = _find_matching_catalog_meals(question, pref)
            if matched_meals:
                lines = [f"**Safe {pref} Meal Suggestions**"]
                for m in matched_meals:
                    lines.append(f"- **{m['food_name']}** ({m['quantity']}) — {m['nutrition']}")
                sections.append("\n".join(lines))
            else:
                sections.append(
                    f"**Balanced {pref} Meal Ideas**\n"
                    "- **Breakfast**: Oats porridge with chia or moong dal chilla\n"
                    "- **Lunch**: Multigrain roti or brown rice with dal and sauteed vegetables\n"
                    "- **Dinner**: Vegetable moong dal khichdi or clear vegetable soup\n"
                    "- **Snack**: Roasted makhana, roasted chana, or fresh guava"
                )

    # 11. Condition-specific guidance
    if any(w in q_low for w in ("diabetes", "sugar", "bp", "pressure", "hypertension", "cholesterol", "thyroid", "pcos", "kidney", "acidity", "gerd")):
        risks = evaluate_medical_risks(conditions, allergies, rx_meds, rx_diag)
        if risks:
            safety_flags.extend(risks)
        sections.append(
            "**Condition-Aware Nutrition Guidance**\n"
            "- Prioritize high-fiber whole foods, steady meal timings, and controlled sodium/added sugars.\n"
            "- Always review condition-specific targets with your doctor or registered dietitian."
        )

    if not sections:
        cond_text = ", ".join(conditions) if conditions else "general wellness"
        allergy_text = ", ".join(allergies) if allergies else "none recorded"
        sections.append(
            f"**Nutrition Answer ({pref})**\n"
            f"- **Based on your profile** (Health Conditions: **{cond_text}** | Allergies: **{allergy_text}**):\n"
            "- Stick to whole, minimally processed foods that match your dietary preference and exclude any allergens or avoided items.\n"
            "- If you are asking about a specific food or drink not yet in the Food Database, check its label for added sugar, excess sodium, and allergens, and keep portions moderate."
        )

    sections.append(f"**Safety Note**\n- {MEDICAL_DISCLAIMER}")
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
            "You are the NutriWise May I Help You nutrition doubt assistant.\n"
            "Rules:\n"
            "1. Answer the user's specific question directly and clearly.\n"
            "2. Never diagnose diseases or advise stopping/changing prescribed medicines.\n"
            "3. Always respect user allergies, avoided foods, and dietary preference.\n"
            "4. Remind the user to consult a doctor/dietitian for medical risks.\n"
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
