
from typing import Any

# Actions that the AI is permitted to recommend.
# These are not executed by this agent.
ALLOWED_ACTIONS = {
    "describe_pod",
    "get_pod_logs",
    "get_previous_pod_logs",
    "get_pod_events",
    "get_deployment_status",
    "check_resource_usage",
    "restart_deployment",
    "scale_deployment",
}

HIGH_RISK_ACTIONS = {
    "restart_deployment",
    "scale_deployment",
}


def evaluate_remediation_plan(payload: dict[str, Any] | None = None):
    """
    Validate AI-recommended actions against policy.

    This agent only evaluates recommendations.
    It never executes Kubernetes commands or changes resources.
    """

    payload = payload or {}

    reasoning = payload.get("reasoning", {})
    if not isinstance(reasoning, dict):
        raise ValueError("reasoning must be an object")

    recommendations = reasoning.get("recommended_actions", [])
    if not isinstance(recommendations, list):
        raise ValueError("recommended_actions must be a list")

    risk_level = str(
        reasoning.get("risk_level", "HIGH")
    ).upper()

    if risk_level not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
        risk_level = "HIGH"

    evaluated_actions = []

    for recommendation in recommendations:
        if not isinstance(recommendation, str):
            evaluated_actions.append({
                "recommendation": str(recommendation),
                "policy_status": "REJECTED",
                "reason": "Recommendation must be a string."
            })
            continue

        action = recommendation.strip().lower()

        # Match only exact allowlisted action identifiers.
        if action not in ALLOWED_ACTIONS:
            evaluated_actions.append({
                "recommendation": recommendation,
                "policy_status": "REJECTED",
                "reason": "Action is not in the approved action allowlist."
            })
            continue

        if action in HIGH_RISK_ACTIONS or risk_level in {
            "HIGH",
            "CRITICAL"
        }:
            evaluated_actions.append({
                "recommendation": recommendation,
                "policy_status": "APPROVAL_REQUIRED",
                "reason": "High-risk action requires explicit human approval."
            })
        else:
            evaluated_actions.append({
                "recommendation": recommendation,
                "policy_status": "APPROVAL_REQUIRED",
                "reason": "Human approval is required before execution."
            })

    approved_count = sum(
        item["policy_status"] == "APPROVAL_REQUIRED"
        for item in evaluated_actions
    )

    rejected_count = sum(
        item["policy_status"] == "REJECTED"
        for item in evaluated_actions
    )

    return {
        "resource_name": payload.get("resource_name"),
        "namespace": payload.get("namespace", "default"),
        "risk_level": risk_level,
        "total_recommendations": len(recommendations),
        "approval_required_count": approved_count,
        "rejected_count": rejected_count,
        "actions": evaluated_actions,
        "human_approval_required": True,
        "execution_allowed": False,
        "remediation_executed": False,
    }

