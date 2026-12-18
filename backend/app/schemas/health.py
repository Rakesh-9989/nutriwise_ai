from typing import Literal, Optional
from pydantic import BaseModel, Field


class HealthProfilePayload(BaseModel):
    """User health, allergy, and dietary preference record."""

    age: Optional[int] = Field(default=None, ge=1, le=120)
    gender: str = Field(default="prefer_not_to_say", max_length=40)
    height_cm: Optional[float] = Field(default=None, gt=30, le=260)
    weight_kg: Optional[float] = Field(default=None, gt=10, le=350)
    activity_level: Literal["sedentary", "light", "moderate", "active"] = "moderate"
    calorie_goal: Optional[int] = Field(default=None, ge=800, le=6000)
    health_conditions: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    avoided_foods: list[str] = Field(default_factory=list)
    dietary_preference: Literal[
        "Vegetarian", "Non-Vegetarian", "Vegan", "Eggetarian"
    ] = "Vegetarian"
    health_concerns: str = Field(default="", max_length=1000)
    other_notes: str = Field(default="", max_length=1000)


class PrescriptionConfirmPayload(BaseModel):
    """User-confirmed and editable prescription extraction fields."""

    diagnosis: str = Field(default="", max_length=500)
    medications: list[str] = Field(default_factory=list)
    medical_instructions: str = Field(default="", max_length=1500)
    dietary_restrictions: list[str] = Field(default_factory=list)


class DietPlanGenerateRequest(BaseModel):
    """Request payload for AI-agent diet plan generation with auto or custom duration."""

    duration_mode: Literal["auto", "custom"] = "custom"
    duration_days: Optional[int] = Field(default=None, ge=1, le=90)
    user_requirement: str = Field(default="", max_length=500)
    prescription_id: Optional[str] = None


class SiteContentPayload(BaseModel):
    """Website content managed by administrators."""

    hero_badge: str = Field(min_length=2, max_length=120)
    hero_title: str = Field(min_length=2, max_length=140)
    hero_subtitle: str = Field(min_length=10, max_length=500)
    about_summary: str = Field(min_length=10, max_length=1000)
    health_tip: str = Field(default="", max_length=400)


class ChatQuestionRequest(BaseModel):
    """User doubt submitted to the NutriWise AI nutrition chat board."""

    message: str = Field(min_length=2, max_length=1000)


class DailyCheckinRequest(BaseModel):
    """Daily adherence check-in submitted from the Diet Plan Result view."""

    day: int = Field(ge=1, le=90)
    followed: bool
    reason: str = Field(default="", max_length=300)


class FoodIntakeCreate(BaseModel):
    """Payload for logging daily food intake and optional weight tracking."""

    food_id: Optional[str] = None
    food_name: Optional[str] = Field(default=None, max_length=120)
    quantity_grams: float = Field(gt=0, le=5000)
    meal_type: Literal["breakfast", "lunch", "dinner", "snack"] = "lunch"
    intake_date: Optional[str] = None
    calories_per_100g: Optional[float] = Field(default=None, ge=0, le=1500)
    weight_kg: Optional[float] = Field(default=None, gt=10, le=350)


class WaterLogUpdate(BaseModel):
    """Adjust daily hydration or update daily water preferences."""

    ml_delta: int = Field(default=0, ge=-2000, le=2000)
    intake_date: Optional[str] = Field(default=None, max_length=20)
    goal_ml: Optional[int] = Field(default=None, ge=500, le=8000)
    glass_size_ml: Optional[int] = Field(default=None, ge=100, le=1000)
    reminders_enabled: Optional[bool] = None
    reminder_interval_min: Optional[int] = Field(default=None, ge=15, le=240)
    note: str = Field(default="", max_length=120)


class ActivityLogCreate(BaseModel):
    """Log daily steps, workout duration, and calories burned."""

    workout_type: Literal[
        "Walking",
        "Running",
        "Cycling",
        "Yoga",
        "Strength Training",
        "Swimming",
        "HIIT / Cardio",
    ] = "Walking"
    duration_minutes: int = Field(gt=0, le=720)
    steps: int = Field(default=0, ge=0, le=150000)
    calories_burned: Optional[float] = Field(default=None, ge=0, le=10000)
    distance_km: Optional[float] = Field(default=None, ge=0, le=300)
    activity_date: Optional[str] = Field(default=None, max_length=20)
    notes: str = Field(default="", max_length=240)


class WeightLogCreate(BaseModel):
    """Log a body-weight reading and optional target weight / height update."""

    weight_kg: float = Field(gt=10, le=350)
    target_weight_kg: Optional[float] = Field(default=None, gt=10, le=350)
    height_cm: Optional[float] = Field(default=None, gt=30, le=260)
    recorded_date: Optional[str] = Field(default=None, max_length=20)
    note: str = Field(default="", max_length=200)


class GroceryItemCreate(BaseModel):
    """Add an item to the smart categorized grocery checklist."""

    name: str = Field(min_length=1, max_length=120)
    category: Literal[
        "Produce",
        "Grains & Pulses",
        "Dairy & Protein",
        "Pantry & Nuts",
        "Beverages & Spices",
    ] = "Produce"
    quantity: str = Field(default="1 pack", min_length=1, max_length=60)
    estimated_price: float = Field(default=120.0, ge=0, le=50000)


class GroceryItemToggle(BaseModel):
    """Update checked state for a grocery checklist item."""

    checked: Optional[bool] = None


class NotificationPreferencePayload(BaseModel):
    """Update user nutrition goals, macro targets, and notification preferences."""

    calorie_goal: Optional[int] = Field(default=None, ge=800, le=6000)
    protein_goal_g: Optional[int] = Field(default=None, ge=20, le=400)
    carbs_goal_g: Optional[int] = Field(default=None, ge=20, le=700)
    fats_goal_g: Optional[int] = Field(default=None, ge=10, le=300)
    fiber_goal_g: Optional[int] = Field(default=None, ge=5, le=120)
    water_goal_ml: Optional[int] = Field(default=None, ge=500, le=8000)
    steps_goal: Optional[int] = Field(default=None, ge=1000, le=50000)
    target_weight_kg: Optional[float] = Field(default=None, gt=10, le=350)
    meal_reminders: bool = True
    water_alerts: bool = True
    activity_reminders: bool = True
    goal_updates: bool = True
    reminder_frequency_min: int = Field(default=90, ge=15, le=360)
    email_diet_plan_on_generate: bool = True
    email_daily_alerts: bool = True
    daily_alert_time: str = Field(default="08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
