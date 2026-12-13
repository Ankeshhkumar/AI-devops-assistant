
import pytest
from unittest.mock import patch, MagicMock

from agents.remediation import kubernetes_remediator as remediator


def valid_payload():
    return {
        "action": "restart_deployment",
        "approval_id": "test-approval-123",
        "deployment_name": "ai-backend",
        "namespace": "default",
    }


def test_remediation_disabled_by_default():
    with patch.object(remediator, "REMEDIATION_ENABLED", False):
        result = remediator.remediate_kubernetes_issue(
            valid_payload()
        )

    assert result["status"] == "DISABLED"
    assert result["remediation_executed"] is False


def test_unknown_action_is_rejected():
    payload = valid_payload()
    payload["action"] = "delete_pods"

    with patch.object(remediator, "REMEDIATION_ENABLED", True):
        with pytest.raises(ValueError):
            remediator.remediate_kubernetes_issue(payload)


def test_missing_approval_id_is_rejected():
    payload = valid_payload()
    payload.pop("approval_id")

    with patch.object(remediator, "REMEDIATION_ENABLED", True):
        with pytest.raises(ValueError):
            remediator.remediate_kubernetes_issue(payload)


def test_missing_deployment_name_is_rejected():
    payload = valid_payload()
    payload.pop("deployment_name")

    with patch.object(remediator, "REMEDIATION_ENABLED", True):
        with pytest.raises(ValueError):
            remediator.remediate_kubernetes_issue(payload)


def test_unapproved_request_is_rejected():
    with patch.object(remediator, "REMEDIATION_ENABLED", True), \
         patch.object(
             remediator,
             "claim_approval_for_execution",
             return_value=None
         ):

        with pytest.raises(PermissionError):
            remediator.remediate_kubernetes_issue(valid_payload())


def test_restart_deployment_with_valid_approval():
    mock_deployment = MagicMock()
    mock_deployment.spec.template.metadata.annotations = {}

    mock_apps_api = MagicMock()
    mock_apps_api.read_namespaced_deployment.return_value = (
        mock_deployment
    )

    with patch.object(remediator, "REMEDIATION_ENABLED", True), \
         patch.object(remediator, "load_kubernetes_config"), \
         patch.object(
             remediator,
             "claim_approval_for_execution",
             return_value={"approval_id": "test-approval-123"}
         ) as mock_claim, \
         patch.object(
             remediator,
             "record_approval_execution_result",
             return_value={"status": "EXECUTED"}
         ) as mock_record, \
         patch.object(
             remediator.client,
             "AppsV1Api",
             return_value=mock_apps_api
         ):

        result = remediator.remediate_kubernetes_issue(
            valid_payload()
        )

    assert result["status"] == "EXECUTED"
    assert result["remediation_executed"] is True

    mock_claim.assert_called_once_with(
        approval_id="test-approval-123",
        action="restart_deployment",
        resource_name="ai-backend",
        namespace="default",
    )

    mock_apps_api.patch_namespaced_deployment.assert_called_once()

    mock_record.assert_called_once_with(
        approval_id="test-approval-123",
        success=True,
    )


def test_kubernetes_failure_is_recorded():
    mock_apps_api = MagicMock()
    mock_apps_api.read_namespaced_deployment.side_effect = (
        RuntimeError("Simulated Kubernetes API failure")
    )

    with patch.object(remediator, "REMEDIATION_ENABLED", True), \
         patch.object(remediator, "load_kubernetes_config"), \
         patch.object(
             remediator,
             "claim_approval_for_execution",
             return_value={"approval_id": "test-approval-123"}
         ), \
         patch.object(
             remediator,
             "record_approval_execution_result",
             return_value={"status": "FAILED"}
         ) as mock_record, \
         patch.object(
             remediator.client,
             "AppsV1Api",
             return_value=mock_apps_api
         ):

        with pytest.raises(RuntimeError):
            remediator.remediate_kubernetes_issue(valid_payload())

    mock_record.assert_called_once_with(
        approval_id="test-approval-123",
        success=False,
        error="Simulated Kubernetes API failure",
    )

