from typing import TypedDict, List, Dict, Any


class NutritionState(TypedDict):
    """State passed across nodes in the LangGraph nutrition workflow."""

    user_id: str
    profile: Dict[str, Any]
    foods: List[Dict[str, Any]]
    analysis: List[Dict[str, Any]]
    eligible_foods: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    messages: List[str]
