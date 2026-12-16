from langgraph.graph import StateGraph, START, END
from app.agents.state import NutritionState
from app.agents.nodes import (
    retrieve_profile,
    retrieve_foods,
    analyze_nutrition,
    safety_check,
)


def rank_recommendations(state):
    """Rank eligible foods using starter deterministic rules."""
    eligible = state.get("eligible_foods", [])
    recommendations = []
    for food in eligible:
        recommendations.append(
            {
                "food_id": food["_id"],
                "food_name": food["food_name"],
                "reason": "Passed the configured basic checks",
            }
        )
    return {"recommendations": recommendations}


def build_graph():
    """Compile the LangGraph recommendation workflow."""
    graph = StateGraph(NutritionState)

    graph.add_node("profile", retrieve_profile)
    graph.add_node("foods", retrieve_foods)
    graph.add_node("analysis", analyze_nutrition)
    graph.add_node("safety", safety_check)
    graph.add_node("recommendations", rank_recommendations)

    graph.add_edge(START, "profile")
    graph.add_edge("profile", "foods")
    graph.add_edge("foods", "analysis")
    graph.add_edge("analysis", "safety")
    graph.add_edge("safety", "recommendations")
    graph.add_edge("recommendations", END)

    return graph.compile()


nutrition_graph = build_graph()
