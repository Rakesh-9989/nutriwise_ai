from typing import Dict, Any, List


def normalize_terms(items: List[str]) -> set[str]:
    """Normalize allergen or restriction terms (including singular stems) for deterministic matching."""
    terms: set[str] = set()
    for item in items:
        if isinstance(item, str) and item.strip():
            cleaned = item.strip().lower()
            terms.add(cleaned)
            if cleaned.endswith("s") and len(cleaned) > 3:
                terms.add(cleaned[:-1])
    return terms


def filter_safe_foods(
    foods: List[Dict[str, Any]],
    profile: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Exclude foods that conflict with recorded user allergies."""
    allergies = normalize_terms(profile.get("allergies", []))
    eligible: List[Dict[str, Any]] = []

    for food in foods:
        food_allergens = normalize_terms(food.get("allergens", []))
        if allergies.intersection(food_allergens):
            continue
        eligible.append(food)

    return eligible
