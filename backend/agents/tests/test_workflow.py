import pytest
from unittest.mock import patch

from agents.workflow import run_self_healing_workflow


@patch("agents.workflow.create_approval_request")
@patch("agents.workflow.evaluate_remediation_plan")
@patch("agents.workflow.reason_about_kubernetes_issue")
@patch("agents.workflow.diagnose_kubernetes_issue")
@patch("agents.workflow.detect_kubernetes_issues")
def test_deployment_issue_creates_pending_approval(
    mock_detect,
    mock_diagnose,
    mock_reason,
    mock_policy,
    mock_create_approval,
):
    mock_detect.return_value = {
        "namespace": "default",
        "total_issues": 1,
        "issues": [{
            "resource_name": "ai-backend",
            "namespace": "default",
            "issue_type": "UnavailableReplicas",
            "severity": "HIGH",
            "description": "Deployment has unavailable replicas",
        }],
    }

    mock_diagnose.return_value = {
        "root_cause": "Insufficient available replicas",
        "findings": ["Available replicas are below desired replicas"],
        "evidence": ["Deployment status shows unavailable replicas"],
        "confidence": 0.9,
    }

    mock_reason.return_value = {
        "reasoning": {
            "likely_root_cause": "Deployment availability issue",
            "explanation": "Some replicas are unavailable",
            "recommended_actions": ["restart_deployment"],
            "risk_level": "MEDIUM",
            "confidence": 0.9,
            "evidence_citations": [],
        },
        "sources": [],
    }

    mock_policy.return_value = {
        "actions": [{
            "recommendation": "restart_deployment",
            "policy_status": "APPROVAL_REQUIRED",
            "reason": "Human approval is required",
        }]
    }

    mock_create_approval.return_value = {
        "approval_id": "test-approval-123",
        "status": "PENDING",
    }

    result = run_self_healing_workflow({
        "namespace": "default",
        "max_issues": 10,
    })

    assert result["total_approvals_created"] == 1
    assert result["human_approval_required"] is True
    assert result["remediation_executed"] is False

    mock_create_approval.assert_called_once()


@patch("agents.workflow.create_approval_request")
@patch("agents.workflow.evaluate_remediation_plan")
@patch("agents.workflow.reason_about_kubernetes_issue")
@patch("agents.workflow.diagnose_kubernetes_issue")
@patch("agents.workflow.detect_kubernetes_issues")
def test_natural_language_recommendation_does_not_create_approval(
    mock_detect,
    mock_diagnose,
    mock_reason,
    mock_policy,
    mock_create_approval,
):
    mock_detect.return_value = {
        "namespace": "default",
        "total_issues": 1,
        "issues": [{
            "resource_name": "ai-backend",
            "namespace": "default",
            "issue_type": "UnavailableReplicas",
            "severity": "MEDIUM",
            "description": "Deployment availability issue",
        }],
    }

    mock_diagnose.return_value = {
        "findings": ["Deployment has unavailable replicas"],
        "evidence": ["Deployment status"],
        "confidence": 0.8,
    }

    mock_reason.return_value = {
        "reasoning": {
            "recommended_actions": [
                "Check the deployment logs and investigate the issue"
            ],
            "risk_level": "LOW",
            "confidence": 0.8,
        },
        "sources": [],
    }

    mock_policy.return_value = {
        "actions": [{
            "recommendation": "Check the deployment logs and investigate the issue",
            "policy_status": "REJECTED",
            "reason": "Action is not in the approved action allowlist",
        }]
    }

    result = run_self_healing_workflow({
        "namespace": "default",
        "max_issues": 10,
    })

    assert result["total_approvals_created"] == 0
    mock_create_approval.assert_not_called()


@patch("agents.workflow.detect_kubernetes_issues")
def test_unsupported_node_issue_is_skipped(mock_detect):
    mock_detect.return_value = {
        "namespace": "default",
        "total_issues": 1,
        "issues": [{
            "resource_name": "ai-devops-control-plane",
            "namespace": None,
            "issue_type": "NotReady",
            "severity": "HIGH",
            "description": "Node is not ready",
        }],
    }

    result = run_self_healing_workflow({
        "namespace": "default",
        "max_issues": 10,
    })

    assert result["total_approvals_created"] == 0
    assert result["results"][0]["status"] == "SKIPPED"


def test_invalid_namespace_is_rejected():
    with pytest.raises(ValueError):
        run_self_healing_workflow({"namespace": ""})


def test_invalid_max_issues_is_rejected():
    with pytest.raises(ValueError):
        run_self_healing_workflow({
            "namespace": "default",
            "max_issues": 100,
        })
