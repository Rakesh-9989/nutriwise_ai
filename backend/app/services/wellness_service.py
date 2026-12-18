import csv
from datetime import datetime, timedelta, timezone
from io import BytesIO, StringIO
from typing import Any, Dict, List, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

WORKOUT_BURN_RATES: Dict[str, float] = {
    "Walking": 4.2,
    "Running": 9.8,
    "Cycling": 7.6,
    "Yoga": 3.4,
    "Strength Training": 6.0,
    "Swimming": 8.4,
    "HIIT / Cardio": 9.2,
}

GROCERY_INGREDIENT_MAP: List[Dict[str, Any]] = [
    {"keywords": ["oats", "porridge"], "name": "Rolled Oats", "category": "Grains & Pulses", "quantity": "1 kg pack", "estimated_price": 195.0},
    {"keywords": ["chia"], "name": "Chia Seeds", "category": "Pantry & Nuts", "quantity": "250 g pouch", "estimated_price": 210.0},
    {"keywords": ["berr", "blueberry", "strawberry"], "name": "Mixed Fresh Berries", "category": "Produce", "quantity": "200 g punnet", "estimated_price": 240.0},
    {"keywords": ["idli", "sambar", "rice"], "name": "Brown / Parboiled Rice & Idli Rava", "category": "Grains & Pulses", "quantity": "1 kg", "estimated_price": 135.0},
    {"keywords": ["dal", "moong", "lentil", "rajma", "chana"], "name": "Moong & Toor Dal / Legumes", "category": "Grains & Pulses", "quantity": "1 kg", "estimated_price": 165.0},
    {"keywords": ["roti", "wheat", "phulka", "ragi"], "name": "Whole-Wheat Atta / Millet Flour", "category": "Grains & Pulses", "quantity": "2 kg", "estimated_price": 140.0},
    {"keywords": ["spinach", "greens", "palak", "methi", "broccoli"], "name": "Fresh Spinach & Leafy Greens", "category": "Produce", "quantity": "2 bunches (500 g)", "estimated_price": 75.0},
    {"keywords": ["bottle gourd", "vegetable", "salad", "cucumber", "tomato"], "name": "Seasonal Vegetables & Salad Mix", "category": "Produce", "quantity": "1.5 kg", "estimated_price": 145.0},
    {"keywords": ["guava", "apple", "banana", "papaya", "orange", "fruit"], "name": "Fresh Seasonal Fruits (Guava / Apple)", "category": "Produce", "quantity": "1 kg", "estimated_price": 150.0},
    {"keywords": ["tofu", "paneer", "curd", "yogurt"], "name": "Low-Fat Paneer / Tofu / Curd", "category": "Dairy & Protein", "quantity": "400 g", "estimated_price": 160.0},
    {"keywords": ["egg"], "name": "Farm Eggs", "category": "Dairy & Protein", "quantity": "12 pcs", "estimated_price": 96.0},
    {"keywords": ["chicken", "fish", "salmon"], "name": "Lean Chicken Breast / Fish Fillet", "category": "Dairy & Protein", "quantity": "500 g", "estimated_price": 280.0},
    {"keywords": ["makhana", "almond", "walnut", "flax", "nut"], "name": "Fox Nuts (Makhana) & Almonds", "category": "Pantry & Nuts", "quantity": "250 g", "estimated_price": 230.0},
    {"keywords": ["mint", "coriander", "ginger", "turmeric", "tea"], "name": "Fresh Herbs, Ginger & Green Tea", "category": "Beverages & Spices", "quantity": "1 bundle + pack", "estimated_price": 115.0},
]


def today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def classify_bmi(bmi: Optional[float]) -> str:
    if bmi is None:
        return "Not calculated"
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25.0:
        return "Healthy Weight"
    if bmi < 30.0:
        return "Overweight"
    return "Obese"


def resolve_wellness_settings(profile: Dict[str, Any], saved: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute effective macro targets, water/step goals, and notification preferences."""
    saved = saved or {}
    calorie_goal = int(saved.get("calorie_goal") or profile.get("calorie_goal") or 2000)
    protein_goal = int(saved.get("protein_goal_g") or round((calorie_goal * 0.24) / 4))
    carbs_goal = int(saved.get("carbs_goal_g") or round((calorie_goal * 0.48) / 4))
    fats_goal = int(saved.get("fats_goal_g") or round((calorie_goal * 0.28) / 9))
    fiber_goal = int(saved.get("fiber_goal_g") or 30)
    water_goal_ml = int(saved.get("water_goal_ml") or 2500)
    steps_goal = int(saved.get("steps_goal") or 8000)

    weight_kg = profile.get("weight_kg")
    default_target_weight = round(weight_kg - 2.0, 1) if isinstance(weight_kg, (int, float)) and weight_kg > 52 else weight_kg
    target_weight_kg = saved.get("target_weight_kg")
    if target_weight_kg is None:
        target_weight_kg = default_target_weight

    return {
        "calorie_goal": calorie_goal,
        "protein_goal_g": protein_goal,
        "carbs_goal_g": carbs_goal,
        "fats_goal_g": fats_goal,
        "fiber_goal_g": fiber_goal,
        "water_goal_ml": water_goal_ml,
        "steps_goal": steps_goal,
        "target_weight_kg": target_weight_kg,
        "meal_reminders": bool(saved.get("meal_reminders", True)),
        "water_alerts": bool(saved.get("water_alerts", True)),
        "activity_reminders": bool(saved.get("activity_reminders", True)),
        "goal_updates": bool(saved.get("goal_updates", True)),
        "reminder_frequency_min": int(saved.get("reminder_frequency_min") or 90),
        "email_diet_plan_on_generate": bool(saved.get("email_diet_plan_on_generate", True)),
        "email_daily_alerts": bool(saved.get("email_daily_alerts", True)),
        "daily_alert_time": str(saved.get("daily_alert_time") or "08:00"),
        "last_alert_email_date": saved.get("last_alert_email_date") or "",
    }


def estimate_activity_metrics(
    workout_type: str,
    duration_minutes: int,
    steps: int,
    calories_burned: Optional[float],
    distance_km: Optional[float],
    weight_kg: Optional[float],
) -> Dict[str, Any]:
    """Fill missing burned-calories or distance metrics using validated rate estimates."""
    weight_factor = (float(weight_kg) / 70.0) if weight_kg and weight_kg > 20 else 1.0
    rate = WORKOUT_BURN_RATES.get(workout_type, 5.0)
    computed_calories = (
        round(float(calories_burned), 1)
        if calories_burned is not None and calories_burned > 0
        else round(duration_minutes * rate * weight_factor, 1)
    )
    computed_steps = steps
    if computed_steps <= 0 and workout_type in {"Walking", "Running", "HIIT / Cardio"}:
        steps_per_min = 145 if workout_type == "Running" else 100 if workout_type == "Walking" else 90
        computed_steps = int(duration_minutes * steps_per_min)

    computed_distance = (
        round(float(distance_km), 2)
        if distance_km is not None
        else round(computed_steps * 0.00075, 2)
        if computed_steps > 0
        else 0.0
    )
    return {
        "calories_burned": computed_calories,
        "steps": computed_steps,
        "distance_km": computed_distance,
    }


def extract_groceries_from_plan(plan: Optional[Dict[str, Any]], dietary_preference: str = "Vegetarian") -> List[Dict[str, Any]]:
    """Derive categorized grocery checklist items from a generated diet plan schedule."""
    text_blob = ""
    if plan:
        parts = list(plan.get("recommended_foods") or [])
        for day in plan.get("schedule") or []:
            for slot in ("breakfast", "lunch", "dinner", "snack"):
                meal = day.get(slot)
                if isinstance(meal, dict):
                    parts.append(meal.get("food_name", ""))
                    parts.append(meal.get("quantity", ""))
        text_blob = " ".join(str(p) for p in parts).lower()

    results: List[Dict[str, Any]] = []
    seen_names = set()
    pref_lower = (dietary_preference or "").lower()

    for entry in GROCERY_INGREDIENT_MAP:
        name_lower = entry["name"].lower()
        if pref_lower in {"vegetarian", "vegan"} and any(m in name_lower for m in ["chicken", "fish"]):
            continue
        if pref_lower == "vegan" and any(m in name_lower for m in ["paneer", "curd", "egg"]):
            continue
        if not text_blob or any(kw in text_blob for kw in entry["keywords"]):
            if entry["name"] not in seen_names:
                seen_names.add(entry["name"])
                results.append(
                    {
                        "name": entry["name"],
                        "category": entry["category"],
                        "quantity": entry["quantity"],
                        "estimated_price": entry["estimated_price"],
                        "checked": False,
                        "source": "AI Diet Plan",
                    }
                )

    if len(results) < 5:
        for entry in GROCERY_INGREDIENT_MAP[:6]:
            if entry["name"] not in seen_names:
                seen_names.add(entry["name"])
                results.append(
                    {
                        "name": entry["name"],
                        "category": entry["category"],
                        "quantity": entry["quantity"],
                        "estimated_price": entry["estimated_price"],
                        "checked": False,
                        "source": "Nutrition Essentials",
                    }
                )
    return results


def build_analytics_series(
    intake_docs: List[Dict[str, Any]],
    water_docs: List[Dict[str, Any]],
    activity_docs: List[Dict[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    days: int = 7,
) -> List[Dict[str, Any]]:
    """Aggregate real daily logs across nutrition, hydration, and activity over N days."""
    today = datetime.now(timezone.utc).date()
    intake_by_day: Dict[str, float] = {}
    for d in intake_docs:
        dt = d.get("intake_date") or ""
        intake_by_day[dt] = intake_by_day.get(dt, 0.0) + float(d.get("calories_consumed") or 0)

    water_by_day: Dict[str, int] = {}
    for w in water_docs:
        dt = w.get("intake_date") or ""
        water_by_day[dt] = water_by_day.get(dt, 0) + int(w.get("ml_consumed") or 0)

    burned_by_day: Dict[str, float] = {}
    steps_by_day: Dict[str, int] = {}
    for a in activity_docs:
        dt = a.get("activity_date") or ""
        burned_by_day[dt] = burned_by_day.get(dt, 0.0) + float(a.get("calories_burned") or 0)
        steps_by_day[dt] = steps_by_day.get(dt, 0) + int(a.get("steps") or 0)

    adherence_pct = int((latest_plan or {}).get("adherence_summary", {}).get("adherence_percent") or 0)

    series: List[Dict[str, Any]] = []
    for offset in range(days - 1, -1, -1):
        day_date = today - timedelta(days=offset)
        iso = day_date.isoformat()
        series.append(
            {
                "date": iso,
                "label": day_date.strftime("%b %d"),
                "calories_in": round(intake_by_day.get(iso, 0.0), 1),
                "calories_burned": round(burned_by_day.get(iso, 0.0), 1),
                "water_ml": water_by_day.get(iso, 0),
                "steps": steps_by_day.get(iso, 0),
                "adherence_score": adherence_pct if offset == 0 else (100 if intake_by_day.get(iso, 0) > 0 else 0),
            }
        )
    return series


def generate_wellness_report_pdf(overview: Dict[str, Any], user_name: str, latest_plan: Optional[Dict[str, Any]]) -> bytes:
    """Render a comprehensive NutriWise wellness, macro, hydration, and fitness PDF report."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NutriWellnessTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#166534"),
    )
    h2_style = ParagraphStyle(
        "NutriSection",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#15803d"),
    )

    macros = overview.get("macros", {})
    water = overview.get("water", {})
    fitness = overview.get("fitness", {})
    weight = overview.get("weight", {})
    adherence = (latest_plan or {}).get("adherence_summary", {})

    elements: List[Any] = [
        Paragraph("NutriWise Nutrition, Fitness & Progress Report", title_style),
        Paragraph(
            f"<b>Member:</b> {user_name} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Date:</b> {overview.get('date', today_iso())}",
            styles["Normal"],
        ),
        Spacer(1, 12),
        Paragraph("Daily Nutrition & Wellness KPIs", h2_style),
    ]

    summary_table_data = [
        ["Metric", "Current Value", "Target Goal", "Status"],
        [
            "Calories Consumed",
            f"{macros.get('calories', 0)} kcal",
            f"{macros.get('calorie_goal', 2000)} kcal",
            f"{macros.get('remaining_calories', 0)} kcal remaining",
        ],
        [
            "Protein / Carbs / Fats / Fiber",
            f"{macros.get('protein_g', 0)}g / {macros.get('carbohydrates_g', 0)}g / {macros.get('fats_g', 0)}g / {macros.get('fiber_g', 0)}g",
            f"{macros.get('protein_goal_g', 0)}g / {macros.get('carbs_goal_g', 0)}g / {macros.get('fats_goal_g', 0)}g / {macros.get('fiber_goal_g', 30)}g",
            "Tracked Daily",
        ],
        [
            "Water Intake",
            f"{water.get('ml_consumed', 0)} ml ({water.get('glasses_consumed', 0)} glasses)",
            f"{water.get('goal_ml', 2500)} ml",
            f"{round((water.get('ml_consumed', 0) / max(1, water.get('goal_ml', 2500))) * 100)}%",
        ],
        [
            "Steps & Activity",
            f"{fitness.get('steps', 0)} steps | {fitness.get('calories_burned', 0)} kcal burned",
            f"{fitness.get('steps_goal', 8000)} steps",
            f"{fitness.get('active_minutes', 0)} active mins",
        ],
        [
            "Body Weight & BMI",
            f"{weight.get('current_weight_kg') or '-'} kg (BMI {weight.get('bmi') or '-'})",
            f"{weight.get('target_weight_kg') or '-'} kg",
            weight.get("bmi_category", "Not calculated"),
        ],
        [
            "Active Diet Plan Adherence",
            f"{adherence.get('adherence_percent', 0)}% ({adherence.get('followed_days', 0)}/{adherence.get('total_target_days', 0)} days)",
            "100% completion",
            latest_plan.get("dietary_preference", "None active") if latest_plan else "No active plan",
        ],
    ]

    summary_table = Table(summary_table_data, colWidths=[125, 165, 140, 105], repeatRows=1)
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#166534")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdf4")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 14))
    elements.append(Paragraph("7-Day Nutrition & Activity Trend", h2_style))

    trend_rows = [["Date", "Calories In", "Calories Burned", "Water (ml)", "Steps"]]
    for item in overview.get("analytics_7d", []):
        trend_rows.append(
            [
                item["label"],
                f"{item['calories_in']} kcal",
                f"{item['calories_burned']} kcal",
                f"{item['water_ml']} ml",
                f"{item['steps']}",
            ]
        )
    trend_table = Table(trend_rows, colWidths=[105, 105, 110, 105, 110], repeatRows=1)
    trend_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15803d")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    elements.append(trend_table)
    elements.append(Spacer(1, 14))
    elements.append(
        Paragraph(
            "<b>Medical Disclaimer:</b> NutriWise provides informational nutrition and fitness tracking only. Consult a licensed clinician for medical nutrition therapy.",
            styles["Normal"],
        )
    )
    doc.build(elements)
    return buffer.getvalue()


def generate_wellness_report_csv(overview: Dict[str, Any]) -> str:
    """Export daily nutrition, water, and activity metrics as CSV text."""
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Calories Consumed (kcal)", "Calories Burned (kcal)", "Water Intake (ml)", "Steps", "Adherence (%)"])
    for item in overview.get("analytics_30d", overview.get("analytics_7d", [])):
        writer.writerow(
            [
                item["date"],
                item["calories_in"],
                item["calories_burned"],
                item["water_ml"],
                item["steps"],
                item["adherence_score"],
            ]
        )
    return output.getvalue()
