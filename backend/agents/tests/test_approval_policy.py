
import pytest

from agents.approval.policy_agent import evaluate_remediation_plan


def test_unknown_action_is_rejected():
    result = evaluate_remediation_plan({
        "resource_name": "test-pod",
        "reasoning": {
            "risk_level": "LOW",
            "recommended_actions": [
                "delete all pods"
            ]
        }
    })

    assert result["rejected_count"] == 1
    assert result["actions"][0]["policy_status"] == "REJECTED"
    assert result["execution_allowed"] is False


def test_allowlisted_action_requires_approval():
    result = evaluate_remediation_plan({
        "resource_name": "test-pod",
        "reasoning": {
            "risk_level": "LOW",
            "recommended_actions": [
                "restart_deployment"
            ]
        }
    })

    assert result["approval_required_count"] == 1
    assert result["actions"][0]["policy_status"] == "APPROVAL_REQUIRED"
    assert result["human_approval_required"] is True
    assert result["remediation_executed"] is False


def test_high_risk_action_requires_approval():
    result = evaluate_remediation_plan({
        "reasoning": {
            "risk_level": "HIGH",
            "recommended_actions": [
                "describe_pod"
            ]
        }
    })

    assert result["actions"][0]["policy_status"] == "APPROVAL_REQUIRED"


def test_invalid_risk_level_defaults_to_high():
    result = evaluate_remediation_plan({
        "reasoning": {
            "risk_level": "UNKNOWN",
            "recommended_actions": [
                "describe_pod"
            ]
        }
    })

    assert result["risk_level"] == "HIGH"


def test_empty_recommendations():
    result = evaluate_remediation_plan({
        "reasoning": {
            "risk_level": "LOW",
            "recommended_actions": []
        }
    })

    assert result["total_recommendations"] == 0
    assert result["approval_required_count"] == 0
    assert result["rejected_count"] == 0


def test_invalid_recommendations_type():
    with pytest.raises(ValueError):
        evaluate_remediation_plan({
            "reasoning": {
                "recommended_actions": "restart_deployment"
            }
        })


def test_invalid_reasoning_type():
    with pytest.raises(ValueError):
        evaluate_remediation_plan({
            "reasoning": "invalid"
        })

