from typing import Literal, Optional
from pydantic import BaseModel, Field


class HealthProfilePayload(BaseModel):
    """User health, allergy, and dietary preference record."""

    age: Optional[int] = Field(default=None, ge=1, le=120)
    gender: str = Field(default="prefer_not_to_say", max_length=40)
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
