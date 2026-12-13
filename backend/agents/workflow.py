
from uuid import uuid4
from typing import Any

from agents.detection.kubernetes_detector import (
    detect_kubernetes_issues,
)
from agents.diagnostic.kubernetes_diagnostics import (
    diagnose_kubernetes_issue,
)
from agents.reasoning.kubernetes_reasoner import (
    reason_about_kubernetes_issue,
)
from agents.approval.policy_agent import (
    evaluate_remediation_plan,
)
from services.approval_service import create_approval_request


SUPPORTED_POD_ISSUES = {
    "CrashLoopBackOff",
    "ImagePullBackOff",
    "ErrImagePull",
    "HighRestartCount",
    "Pending",
    "Failed",
}

SUPPORTED_DEPLOYMENT_ISSUES = {
    "UnavailableReplicas",
}

# Only this explicitly supported action can create
# a Kubernetes remediation approval request.
APPROVABLE_REMEDIATION_ACTIONS = {
    "restart_deployment",
}


def run_self_healing_workflow(
    payload: dict[str, Any] | None = None
):
    """
    Supervised Kubernetes troubleshooting workflow.

    Detection -> Diagnostics -> AI Reasoning -> Policy
    -> Human Approval Request.

    This workflow does not execute remediation.
    """

    payload = payload or {}

    namespace = payload.get("namespace", "default")

    if not isinstance(namespace, str) or not namespace.strip():
        raise ValueError("A valid namespace is required.")

    namespace = namespace.strip()

    max_issues = payload.get("max_issues", 10)

    if (
        not isinstance(max_issues, int)
        or isinstance(max_issues, bool)
        or not 1 <= max_issues <= 25
    ):
        raise ValueError("max_issues must be between 1 and 25.")

    workflow_id = str(uuid4())

    # 1. Detection
    detection = detect_kubernetes_issues({
        "namespace": namespace
    })

    detected_issues = detection.get("issues", [])

    results = []
    approvals_created = []

    # Process only a bounded number of detected issues.
    for issue in detected_issues[:max_issues]:

        issue_type = issue.get("issue_type")
        resource_name = issue.get("resource_name")
        issue_namespace = issue.get("namespace") or namespace

        if not resource_name:
            results.append({
                "issue": issue,
                "status": "SKIPPED",
                "reason": "Missing resource name."
            })
            continue

        # 2. Determine supported diagnostic resource type.
        if issue_type in SUPPORTED_DEPLOYMENT_ISSUES:
            resource_type = "deployment"

        elif issue_type in SUPPORTED_POD_ISSUES:
            resource_type = "pod"

        else:
            results.append({
                "issue": issue,
                "status": "SKIPPED",
                "reason": (
                    "No supported diagnostic mapping for this issue type."
                )
            })
            continue

        try:
            # 3. Diagnostics
            diagnostic = diagnose_kubernetes_issue({
                "resource_name": resource_name,
                "resource_type": resource_type,
                "namespace": issue_namespace,
            })

            # 4. AI Reasoning + RAG
            reasoning_result = reason_about_kubernetes_issue({
                "resource_name": resource_name,
                "resource_type": resource_type,
                "namespace": issue_namespace,
                "findings": diagnostic.get("findings", []),
                "evidence": diagnostic.get("evidence", []),
            })

            reasoning = reasoning_result.get("reasoning", {})

            # 5. Policy evaluation
            policy = evaluate_remediation_plan({
                "resource_name": resource_name,
                "namespace": issue_namespace,
                "reasoning": reasoning,
            })

            issue_approvals = []

            # 6. Create approval only for an exact,
            # allowlisted action on a deployment.
            for action_result in policy.get("actions", []):

                action = action_result.get("recommendation")

                if (
                    action != "restart_deployment"
                    or action not in APPROVABLE_REMEDIATION_ACTIONS
                    or resource_type != "deployment"
                    or action_result.get("policy_status")
                    != "APPROVAL_REQUIRED"
                ):
                    continue

                approval_id = create_approval_request(
                    execution_id=workflow_id,
                    action=action,
                    resource_name=resource_name,
                    namespace=issue_namespace,
                )

                approval_record = {
                    "approval_id": approval_id,
                    "action": action,
                    "resource_name": resource_name,
                    "namespace": issue_namespace,
                    "status": "PENDING",
                }

                issue_approvals.append(approval_record)
                approvals_created.append(approval_record)

            results.append({
                "issue": issue,
                "resource_type": resource_type,
                "diagnostics": diagnostic,
                "reasoning": reasoning_result,
                "policy": policy,
                "approvals": issue_approvals,
                "status": "COMPLETED",
            })

        except Exception as exc:
            # Preserve results from other issues if one fails.
            results.append({
                "issue": issue,
                "resource_type": resource_type,
                "status": "FAILED",
                "error": str(exc),
            })

    return {
        "workflow_id": workflow_id,
        "namespace": namespace,
        "detection": {
            "total_issues": detection.get("total_issues", 0),
            "processed_issues": min(
                len(detected_issues),
                max_issues
            ),
        },
        "results": results,
        "total_approvals_created": len(approvals_created),
        "approvals": approvals_created,
        "human_approval_required": True,
        "remediation_executed": False,
        "workflow_status": (
            "COMPLETED"
            if all(
                item["status"] != "FAILED"
                for item in results
            )
            else "PARTIALLY_FAILED"
        ),
    }

