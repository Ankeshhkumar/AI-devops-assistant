
from typing import Any
from datetime import datetime, timezone

from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException
import logging
logger = logging.getLogger(__name__)

from agents.config import (
    KUBERNETES_NAMESPACE,
    REMEDIATION_ENABLED,
)

from services.approval_service import (
    claim_approval_for_execution,
    record_approval_execution_result,
)


# Scaling is temporarily excluded until its replica count
# can be bound to the human approval record.
ALLOWED_ACTIONS = {
    "restart_deployment",
}


def load_kubernetes_config():
    """Load in-cluster or local Kubernetes configuration."""
    try:
        config.load_incluster_config()
    except ConfigException:
        config.load_kube_config()


def remediate_kubernetes_issue(
    payload: dict[str, Any] | None = None
):
    """
    Execute a Kubernetes action only after verifying and
    atomically claiming its PostgreSQL approval.

    Remediation remains disabled by default.
    """

    payload = payload or {}

    # Global safety switch
    if not REMEDIATION_ENABLED:
        return {
            "status": "DISABLED",
            "message": "Kubernetes remediation is disabled.",
            "remediation_executed": False,
        }

    action = payload.get("action")
    approval_id = payload.get("approval_id")
    namespace = payload.get(
        "namespace",
        KUBERNETES_NAMESPACE,
    )
    deployment_name = payload.get("deployment_name")

    # Validate action
    if action not in ALLOWED_ACTIONS:
        raise ValueError("Action is not allowlisted.")

    # Validate approval ID
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise ValueError("A valid approval_id is required.")

    # Validate deployment name
    if (
        not isinstance(deployment_name, str)
        or not deployment_name.strip()
    ):
        raise ValueError("A valid deployment_name is required.")

    # Validate namespace
    if not isinstance(namespace, str) or not namespace.strip():
        raise ValueError("A valid namespace is required.")

    # Atomically claim the exact approved action and resource.
    approval = claim_approval_for_execution(
        approval_id=approval_id,
        action=action,
        resource_name=deployment_name,
        namespace=namespace,
    )

    if approval is None:
        raise PermissionError(
            "Approval is missing, mismatched, not approved, "
            "or has already been claimed."
        )

    # Approval is now EXECUTING and cannot be claimed again.
    try:
        load_kubernetes_config()

        apps_api = client.AppsV1Api()

        if action == "restart_deployment":

            deployment = apps_api.read_namespaced_deployment(
                name=deployment_name,
                namespace=namespace,
            )

            annotations = (
                deployment.spec.template.metadata.annotations or {}
            )

            annotations[
                "ai-devops-assistant/restarted-at"
            ] = datetime.now(timezone.utc).isoformat()

            deployment.spec.template.metadata.annotations = annotations

            apps_api.patch_namespaced_deployment(
                name=deployment_name,
                namespace=namespace,
                body=deployment,
            )

            result = {
                "status": "EXECUTED",
                "action": action,
                "approval_id": approval_id,
                "deployment_name": deployment_name,
                "namespace": namespace,
                "remediation_executed": True,
                "message": "Deployment restart requested successfully.",
            }

        else:
            raise ValueError("Unsupported remediation action.")

        # Persist successful execution.
        recorded = record_approval_execution_result(
            approval_id=approval_id,
            success=True,
        )

        if recorded is None:
            raise RuntimeError(
                "Unable to record successful execution status."
            )

        return result

    except Exception as exc:
        # Record execution failure without hiding the original error.
        try:
            record_approval_execution_result(
                approval_id=approval_id,
                success=False,
                error=str(exc)[:4000],
            )
        except Exception:
            # Log the recording failure without hiding the original error.
            logger.exception(
                "Failed to record remediation failure for approval_id=%s",
                approval_id,
            )

        raise

