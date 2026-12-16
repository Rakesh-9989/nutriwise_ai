from io import BytesIO
from typing import Any, Dict, List, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MEDICAL_DISCLAIMER = (
    "IMPORTANT: This AI-generated diet plan provides general informational nutrition "
    "suggestions only and is NOT a medical prescription or diagnosis. Never stop or "
    "change prescribed medications. Consult a doctor or registered dietitian before "
    "starting any restrictive diet for a medical condition."
)

MEAL_CATALOG: Dict[str, List[Dict[str, Any]]] = {
    "breakfast": [
        {
            "food_name": "Oats porridge with chia seeds and berries",
            "quantity": "1 bowl (50g dry oats + 1 tbsp chia)",
            "nutrition": "310 kcal | 11g protein | 48g carbs | 8g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["oats", "chia", "berries"],
            "tags": ["diabetes", "cholesterol", "heart", "high_fiber"],
        },
        {
            "food_name": "Steamed idli with mixed vegetable sambar",
            "quantity": "3 idlis + 1 cup sambar",
            "nutrition": "320 kcal | 10g protein | 58g carbs | 4g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "lentils", "vegetables"],
            "tags": ["low_fat", "digestive", "heart"],
        },
        {
            "food_name": "Moong dal chilla with mint coriander chutney",
            "quantity": "2 medium chillas (120g)",
            "nutrition": "290 kcal | 15g protein | 38g carbs | 7g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong dal", "lentils", "coriander"],
            "tags": ["diabetes", "thyroid", "pcos", "high_protein"],
        },
        {
            "food_name": "Vegetable poha with roasted flaxseeds",
            "quantity": "1 medium plate (180g)",
            "nutrition": "275 kcal | 7g protein | 46g carbs | 6g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["flattened rice", "peas", "flaxseeds"],
            "tags": ["low_fat", "heart"],
        },
        {
            "food_name": "Vegetable besan cheela with grated lauki",
            "quantity": "2 cheelas (130g)",
            "nutrition": "285 kcal | 13g protein | 36g carbs | 8g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpea flour", "bottle gourd", "spices"],
            "tags": ["diabetes", "pcos", "gluten_free"],
        },
        {
            "food_name": "Whole-wheat vegetable upma with curry leaves",
            "quantity": "1 bowl (180g)",
            "nutrition": "295 kcal | 9g protein | 49g carbs | 6g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["wheat", "carrots", "beans"],
            "tags": ["high_fiber", "diabetes"],
        },
        {
            "food_name": "Boiled egg whites with whole-grain toast and spinach",
            "quantity": "3 egg whites + 2 slices toast",
            "nutrition": "300 kcal | 19g protein | 34g carbs | 6g fats | 5g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "wheat", "spinach"],
            "tags": ["high_protein", "pcos", "thyroid"],
        },
        {
            "food_name": "Ragi malt porridge with crushed almonds",
            "quantity": "1 cup (250ml)",
            "nutrition": "265 kcal | 8g protein | 42g carbs | 7g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["ragi", "almonds"],
            "tags": ["anemia", "diabetes", "gluten_free"],
        },
    ],
    "lunch": [
        {
            "food_name": "Whole-wheat roti, yellow dal tadka, and sauteed greens",
            "quantity": "2 rotis + 1 cup dal + 1 cup vegetables",
            "nutrition": "460 kcal | 18g protein | 70g carbs | 10g fats | 11g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["wheat", "lentils", "spinach", "vegetables"],
            "tags": ["diabetes", "heart", "high_fiber"],
        },
        {
            "food_name": "Brown rice, rajma curry, and cucumber tomato salad",
            "quantity": "1 cup brown rice + 1 cup rajma + salad",
            "nutrition": "480 kcal | 17g protein | 78g carbs | 8g fats | 12g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "kidney beans", "cucumber", "tomato"],
            "tags": ["diabetes", "cholesterol", "high_fiber"],
        },
        {
            "food_name": "Quinoa vegetable pulao with roasted chickpeas",
            "quantity": "1.5 cups (260g)",
            "nutrition": "440 kcal | 16g protein | 64g carbs | 11g fats | 10g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["quinoa", "chickpeas", "vegetables"],
            "tags": ["diabetes", "pcos", "gluten_free"],
        },
        {
            "food_name": "Millet bhakri with palak tofu/paneer and carrot salad",
            "quantity": "2 bhakri + 1 cup curry",
            "nutrition": "470 kcal | 20g protein | 60g carbs | 14g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["millet", "spinach", "tofu", "carrot"],
            "tags": ["anemia", "gluten_free", "diabetes"],
        },
        {
            "food_name": "Grilled chicken breast with quinoa and steamed broccoli",
            "quantity": "130g chicken + 1 cup quinoa + broccoli",
            "nutrition": "465 kcal | 36g protein | 42g carbs | 12g fats | 8g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "quinoa", "broccoli"],
            "tags": ["high_protein", "diabetes", "pcos"],
        },
        {
            "food_name": "Baked salmon/rohu fish with herbed sweet potato and greens",
            "quantity": "130g fish + 150g sweet potato",
            "nutrition": "455 kcal | 30g protein | 40g carbs | 16g fats | 7g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["fish", "sweet potato", "greens"],
            "tags": ["heart", "cholesterol", "thyroid"],
        },
        {
            "food_name": "Chana masala with 2 multigrain phulkas and cabbage slaw",
            "quantity": "1 cup chana + 2 phulkas",
            "nutrition": "450 kcal | 16g protein | 68g carbs | 9g fats | 12g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpeas", "wheat", "cabbage"],
            "tags": ["diabetes", "cholesterol", "high_fiber"],
        },
        {
            "food_name": "Egg curry with brown rice and steamed green beans",
            "quantity": "2 boiled eggs + 1 cup brown rice",
            "nutrition": "475 kcal | 22g protein | 56g carbs | 15g fats | 7g fiber",
            "diet_types": ["Eggetarian", "Non-Vegetarian"],
            "ingredients": ["egg", "rice", "green beans"],
            "tags": ["high_protein", "thyroid"],
        },
    ],
    "dinner": [
        {
            "food_name": "Vegetable moong dal khichdi with bottle gourd",
            "quantity": "1.5 bowls (250g)",
            "nutrition": "350 kcal | 13g protein | 58g carbs | 5g fats | 7g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["rice", "moong dal", "bottle gourd"],
            "tags": ["digestive", "low_fat", "diabetes"],
        },
        {
            "food_name": "Stir-fried mixed vegetables with grilled tofu and clear soup",
            "quantity": "250g veggies + 100g tofu",
            "nutrition": "330 kcal | 18g protein | 30g carbs | 13g fats | 8g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["tofu", "broccoli", "bell pepper", "carrot"],
            "tags": ["diabetes", "pcos", "low_sodium"],
        },
        {
            "food_name": "Oats vegetable soup with whole-grain multigrain roti",
            "quantity": "1 large bowl soup + 1 roti",
            "nutrition": "315 kcal | 11g protein | 50g carbs | 6g fats | 8g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["oats", "wheat", "carrots", "peas"],
            "tags": ["heart", "cholesterol", "low_fat"],
        },
        {
            "food_name": "Lauki chana dal sabzi with 2 jowar rotis",
            "quantity": "1 cup sabzi + 2 jowar rotis",
            "nutrition": "370 kcal | 13g protein | 60g carbs | 7g fats | 10g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["bottle gourd", "chana dal", "jowar"],
            "tags": ["diabetes", "gluten_free", "high_fiber"],
        },
        {
            "food_name": "Moong sprout salad bowl with lemon and roasted pumpkin seeds",
            "quantity": "1 large bowl (220g)",
            "nutrition": "310 kcal | 17g protein | 40g carbs | 8g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["moong sprouts", "pumpkin seeds", "cucumber"],
            "tags": ["pcos", "diabetes", "anemia"],
        },
        {
            "food_name": "Herb-baked chicken soup with zucchini and carrots",
            "quantity": "1 large bowl (300ml)",
            "nutrition": "340 kcal | 29g protein | 22g carbs | 11g fats | 5g fiber",
            "diet_types": ["Non-Vegetarian"],
            "ingredients": ["chicken", "zucchini", "carrot"],
            "tags": ["high_protein", "low_carb", "digestive"],
        },
        {
            "food_name": "Masoor dal soup with sauteed okra and 1 millet roti",
            "quantity": "1 cup soup + 1 roti",
            "nutrition": "345 kcal | 15g protein | 54g carbs | 6g fats | 9g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["red lentils", "okra", "millet"],
            "tags": ["diabetes", "anemia", "heart"],
        },
    ],
    "snack": [
        {
            "food_name": "Roasted makhana (fox nuts) lightly spiced",
            "quantity": "1 cup (30g)",
            "nutrition": "110 kcal | 3g protein | 20g carbs | 1g fats | 2g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["fox nuts"],
            "tags": ["diabetes", "low_fat"],
        },
        {
            "food_name": "Fresh guava slices with a pinch of black pepper",
            "quantity": "1 medium guava (120g)",
            "nutrition": "82 kcal | 3g protein | 17g carbs | 1g fats | 6g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["guava"],
            "tags": ["diabetes", "high_fiber", "anemia"],
        },
        {
            "food_name": "Roasted chana (chickpeas) with cucumber sticks",
            "quantity": "30g chana + 1/2 cup cucumber",
            "nutrition": "125 kcal | 6g protein | 19g carbs | 2g fats | 5g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["chickpeas", "cucumber"],
            "tags": ["diabetes", "pcos", "high_fiber"],
        },
        {
            "food_name": "Soaked walnuts and pumpkin seeds",
            "quantity": "4 walnut halves + 1 tbsp seeds",
            "nutrition": "155 kcal | 5g protein | 4g carbs | 14g fats | 2g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["walnuts", "pumpkin seeds"],
            "tags": ["heart", "cholesterol", "thyroid"],
        },
        {
            "food_name": "Apple slices with cinnamon",
            "quantity": "1 medium apple (150g)",
            "nutrition": "80 kcal | 0.4g protein | 21g carbs | 0.2g fats | 4g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["apple", "cinnamon"],
            "tags": ["diabetes", "heart"],
        },
        {
            "food_name": "Steamed sweet corn & bell pepper cup",
            "quantity": "1 small cup (100g)",
            "nutrition": "105 kcal | 3.5g protein | 21g carbs | 1.5g fats | 3g fiber",
            "diet_types": ["Vegetarian", "Vegan", "Eggetarian", "Non-Vegetarian"],
            "ingredients": ["corn", "bell pepper"],
            "tags": ["low_fat"],
        },
    ],
}


def _normalize_list(items: List[str]) -> List[str]:
    return [i.strip().lower() for i in items if isinstance(i, str) and i.strip()]


def evaluate_medical_risks(
    conditions: List[str],
    allergies: List[str],
    medications: List[str],
    diagnosis: str,
) -> List[str]:
    """Identify medical risks and drug-food interactions requiring clinical review."""
    combined_cond = " ".join(_normalize_list(conditions) + [diagnosis.lower()])
    combined_meds = " ".join(_normalize_list(medications))
    flags: List[str] = []

    if allergies:
        flags.append(
            f"Recorded allergies ({', '.join(allergies)}): Verify all packaged ingredients and cross-contamination risks before eating."
        )

    serious_keywords = {
        "kidney": "Kidney / renal conditions require strict potassium, phosphorus, protein, and fluid limits set by a nephrologist.",
        "renal": "Kidney / renal conditions require strict potassium, phosphorus, protein, and fluid limits set by a nephrologist.",
        "heart": "Cardiac conditions require clinician-approved sodium and saturated-fat targets.",
        "liver": "Liver conditions require individualized protein and sodium guidance from a physician.",
        "pregnant": "Pregnancy nutrition requires obstetrician-approved calorie, iron, and folate targets.",
        "pregnancy": "Pregnancy nutrition requires obstetrician-approved calorie, iron, and folate targets.",
        "type 1": "Type 1 diabetes requires coordinated carbohydrate-to-insulin matching with your endocrinologist.",
        "cancer": "Oncology nutrition requires supervision from a clinical oncology dietitian.",
    }
    for kw, message in serious_keywords.items():
        if kw in combined_cond and message not in flags:
            flags.append(message)

    if "diabetes" in combined_cond or "metformin" in combined_meds or "insulin" in combined_meds:
        flags.append(
            "Diabetes / glucose-lowering medication detected: Do not skip meals or adjust medication doses without consulting your doctor."
        )
    if "warfarin" in combined_meds:
        flags.append(
            "Warfarin interaction risk: Keep Vitamin K intake (e.g., spinach, leafy greens) consistent and review with your physician."
        )
    if any(m in combined_meds for m in ("atorvastatin", "rosuvastatin", "simvastatin", "amlodipine")):
        flags.append(
            "Medication interaction risk: Avoid grapefruit and grapefruit juice while taking statins or calcium-channel blockers."
        )
    if any(m in combined_meds for m in ("levothyroxine", "thyronorm")):
        flags.append(
            "Thyroid medication timing: Take thyroid medication on an empty stomach and separate calcium, iron, or soy foods by at least 4 hours."
        )

    return flags


def _is_meal_safe(
    meal: Dict[str, Any],
    dietary_preference: str,
    excluded_terms: List[str],
) -> bool:
    if dietary_preference not in meal["diet_types"]:
        return False

    haystack = (
        meal["food_name"].lower() + " " + " ".join(meal["ingredients"]).lower()
    )
    for term in excluded_terms:
        if term and term in haystack:
            return False
    return True


def _pick_pool(
    slot: str,
    dietary_preference: str,
    excluded_terms: List[str],
) -> List[Dict[str, Any]]:
    safe = [
        m
        for m in MEAL_CATALOG[slot]
        if _is_meal_safe(m, dietary_preference, excluded_terms)
    ]
    if safe:
        return safe
    # Safe fallback: filter only by diet preference if custom avoidance filtered everything
    fallback = [
        m for m in MEAL_CATALOG[slot] if dietary_preference in m["diet_types"]
    ]
    return fallback or MEAL_CATALOG[slot]


def generate_diet_plan_data(
    profile: Dict[str, Any],
    prescription: Optional[Dict[str, Any]],
    duration_days: int,
    db_foods: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build a personalized, non-repetitive 7, 14, or 30 day diet plan."""
    conditions = profile.get("health_conditions", [])
    allergies = profile.get("allergies", [])
    avoided_foods = profile.get("avoided_foods", [])
    dietary_preference = profile.get("dietary_preference", "Vegetarian")

    rx_diagnosis = ""
    rx_meds: List[str] = []
    rx_restrictions: List[str] = []
    if prescription:
        rx_diagnosis = prescription.get("diagnosis", "")
        rx_meds = prescription.get("medications", [])
        rx_restrictions = prescription.get("dietary_restrictions", [])

    # Extract allergen/avoid keywords from allergies, avoided foods, and prescription restrictions
    excluded_terms = _normalize_list(allergies + avoided_foods)
    restriction_text = " ".join(_normalize_list(rx_restrictions))
    if "no dairy" in restriction_text or "avoid milk" in restriction_text:
        excluded_terms.extend(["paneer", "milk", "yogurt", "curd"])
    if "gluten" in restriction_text:
        excluded_terms.extend(["wheat", "roti", "phulka", "toast", "upma"])

    b_pool = _pick_pool("breakfast", dietary_preference, excluded_terms)
    l_pool = _pick_pool("lunch", dietary_preference, excluded_terms)
    d_pool = _pick_pool("dinner", dietary_preference, excluded_terms)
    s_pool = _pick_pool("snack", dietary_preference, excluded_terms)

    schedule: List[Dict[str, Any]] = []
    for day_idx in range(duration_days):
        b = b_pool[(day_idx * 1) % len(b_pool)]
        l = l_pool[(day_idx * 1 + (day_idx // len(l_pool))) % len(l_pool)]
        d = d_pool[(day_idx * 1 + (day_idx // len(d_pool))) % len(d_pool)]
        s = s_pool[day_idx % len(s_pool)]
        schedule.append(
            {
                "day": day_idx + 1,
                "breakfast": {
                    "food_name": b["food_name"],
                    "quantity": b["quantity"],
                    "nutrition": b["nutrition"],
                },
                "lunch": {
                    "food_name": l["food_name"],
                    "quantity": l["quantity"],
                    "nutrition": l["nutrition"],
                },
                "dinner": {
                    "food_name": d["food_name"],
                    "quantity": d["quantity"],
                    "nutrition": d["nutrition"],
                },
                "snack": {
                    "food_name": s["food_name"],
                    "quantity": s["quantity"],
                    "nutrition": s["nutrition"],
                },
            }
        )

    # Recommended foods also include safe items from MongoDB db.foods
    recommended_foods = [
        b_pool[0]["food_name"],
        l_pool[0]["food_name"],
        d_pool[0]["food_name"],
        s_pool[0]["food_name"],
    ]
    for food in db_foods:
        fname = food.get("food_name", "")
        f_allergens = _normalize_list(food.get("allergens", []))
        if fname and not any(a in excluded_terms for a in f_allergens):
            if fname.lower() not in " ".join(recommended_foods).lower():
                recommended_foods.append(f"{fname} ({food.get('food_category', 'Whole Food')})")
        if len(recommended_foods) >= 8:
            break

    foods_to_limit = list(
        dict.fromkeys(
            [f"Allergen: {a}" for a in allergies]
            + [f"Avoided: {f}" for f in avoided_foods]
            + rx_restrictions
            + [
                "Sugary drinks, refined sweets, and deep-fried snacks",
                "Excessive sodium / packaged ultra-processed foods",
            ]
        )
    )

    cond_text = " ".join(_normalize_list(conditions) + [rx_diagnosis.lower()])
    if "kidney" in cond_text or "renal" in cond_text:
        water_guidance = "Follow your nephrologist's individualized daily fluid limit rather than a general water target."
    else:
        water_guidance = "Aim for 2.0–2.5 liters (8–10 glasses) of plain water spread evenly through the day, unless your doctor advises otherwise."

    risk_flags = evaluate_medical_risks(conditions, allergies, rx_meds, rx_diagnosis)

    return {
        "duration_days": duration_days,
        "dietary_preference": dietary_preference,
        "health_conditions": conditions,
        "allergies": allergies,
        "avoided_foods": avoided_foods,
        "confirmed_prescription_diagnosis": rx_diagnosis,
        "recommended_foods": recommended_foods,
        "foods_to_limit": foods_to_limit,
        "water_intake_guidance": water_guidance,
        "medical_risk_flags": risk_flags,
        "requires_professional_review": bool(risk_flags or conditions or rx_diagnosis),
        "safety_disclaimer": MEDICAL_DISCLAIMER,
        "schedule": schedule,
    }


def generate_diet_plan_pdf(plan: Dict[str, Any], user_name: str) -> bytes:
    """Render a diet plan document into a downloadable PDF byte stream."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NutriTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#0f766e"),
    )
    elements: List[Any] = [
        Paragraph("NutriWise Personalized Diet Plan", title_style),
        Paragraph(
            f"<b>Prepared for:</b> {user_name} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Duration:</b> {plan.get('duration_days')} Days &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Preference:</b> {plan.get('dietary_preference')}",
            styles["Normal"],
        ),
        Paragraph(
            f"<b>AI Agent Duration Rationale:</b> {plan.get('duration_reason', 'Tailored to user profile.')}",
            styles["Normal"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Medical Safety Notice:</b> {plan.get('safety_disclaimer', MEDICAL_DISCLAIMER)}",
            styles["Normal"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Water Intake Guidance:</b> {plan.get('water_intake_guidance', '')}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    if plan.get("medical_risk_flags"):
        elements.append(Paragraph("<b>Medical Review Flags:</b>", styles["Heading3"]))
        for flag in plan["medical_risk_flags"]:
            elements.append(Paragraph(f"- {flag}", styles["Normal"]))
        elements.append(Spacer(1, 10))

    table_data = [["Day", "Breakfast (Morning)", "Lunch (Afternoon)", "Dinner (Night)", "Healthy Snack"]]
    for item in plan.get("schedule", []):
        table_data.append(
            [
                f"Day {item['day']}",
                Paragraph(
                    f"<b>{item['breakfast']['food_name']}</b><br/>{item['breakfast']['quantity']}<br/><i>{item['breakfast']['nutrition']}</i>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{item['lunch']['food_name']}</b><br/>{item['lunch']['quantity']}<br/><i>{item['lunch']['nutrition']}</i>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{item['dinner']['food_name']}</b><br/>{item['dinner']['quantity']}<br/><i>{item['dinner']['nutrition']}</i>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{item['snack']['food_name']}</b><br/>{item['snack']['quantity']}",
                    styles["Normal"],
                ),
            ]
        )

    table = Table(table_data, colWidths=[42, 130, 130, 130, 108], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdfa")]),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buffer.getvalue()
