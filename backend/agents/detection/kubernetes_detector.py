
from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException

from agents.config import KUBERNETES_NAMESPACE
from agents.models import DetectedIssue


def load_kubernetes_config():
    """Load Kubernetes configuration for local or in-cluster execution."""
    try:
        config.load_incluster_config()
    except ConfigException:
        config.load_kube_config()


def detect_kubernetes_issues(payload=None):
    """
    Read-only Kubernetes health detection.

    Detects:
    - CrashLoopBackOff
    - ImagePullBackOff
    - ErrImagePull
    - Pending pods
    - Failed pods
    - Container restart counts
    - Unavailable deployment replicas
    - NotReady nodes
    - Kubernetes warning events
    """

    payload = payload or {}

    namespace = payload.get(
        "namespace",
        KUBERNETES_NAMESPACE
    )

    load_kubernetes_config()

    core_api = client.CoreV1Api()
    apps_api = client.AppsV1Api()

    issues = []

    # 1. Detect unhealthy pods and containers
    pods = core_api.list_namespaced_pod(
        namespace=namespace
    )

    for pod in pods.items:

        pod_name = pod.metadata.name
        pod_status = pod.status

        if pod_status is None:
            continue

        container_statuses = (
            pod_status.container_statuses or []
        )

        for container in container_statuses:

            waiting = (
                container.state.waiting
                if container.state
                else None
            )

            if waiting and waiting.reason in (
                "CrashLoopBackOff",
                "ImagePullBackOff",
                "ErrImagePull",
            ):
                reason = waiting.reason

                issues.append(
                    DetectedIssue(
                        source="Kubernetes",
                        resource_name=pod_name,
                        namespace=namespace,
                        issue_type=reason,
                        severity="HIGH",
                        description=(
                            f"Container {container.name} in pod "
                            f"{pod_name} has state {reason}. "
                            f"Message: "
                            f"{waiting.message or 'No details available'}"
                        )
                    )
                )

            # Detect repeated container restarts
            restart_count = container.restart_count or 0

            if restart_count >= 3:
                issues.append(
                    DetectedIssue(
                        source="Kubernetes",
                        resource_name=pod_name,
                        namespace=namespace,
                        issue_type="HighRestartCount",
                        severity="MEDIUM",
                        description=(
                            f"Container {container.name} in pod "
                            f"{pod_name} has restarted "
                            f"{restart_count} times."
                        )
                    )
                )

        # Detect Pending pods
        if pod_status.phase == "Pending":
            issues.append(
                DetectedIssue(
                    source="Kubernetes",
                    resource_name=pod_name,
                    namespace=namespace,
                    issue_type="Pending",
                    severity="MEDIUM",
                    description=(
                        f"Pod {pod_name} is in Pending state."
                    )
                )
            )

        # Detect Failed pods
        elif pod_status.phase == "Failed":
            issues.append(
                DetectedIssue(
                    source="Kubernetes",
                    resource_name=pod_name,
                    namespace=namespace,
                    issue_type="Failed",
                    severity="HIGH",
                    description=(
                        f"Pod {pod_name} is in Failed state."
                    )
                )
            )

    # 2. Detect deployments with unavailable replicas
    deployments = apps_api.list_namespaced_deployment(
        namespace=namespace
    )

    for deployment in deployments.items:

        desired = (
            deployment.spec.replicas
            if deployment.spec
            and deployment.spec.replicas is not None
            else 0
        )

        available = (
            deployment.status.available_replicas
            if deployment.status
            and deployment.status.available_replicas is not None
            else 0
        )

        unavailable = max(0, desired - available)

        if unavailable > 0:
            issues.append(
                DetectedIssue(
                    source="Kubernetes",
                    resource_name=deployment.metadata.name,
                    namespace=namespace,
                    issue_type="UnavailableReplicas",
                    severity="HIGH",
                    description=(
                        f"Deployment {deployment.metadata.name} "
                        f"has {unavailable} unavailable replicas. "
                        f"Desired: {desired}, Available: {available}."
                    )
                )
            )

    # 3. Detect NotReady nodes
    nodes = core_api.list_node()

    for node in nodes.items:

        conditions = node.status.conditions or []

        ready_condition = next(
            (
                condition
                for condition in conditions
                if condition.type == "Ready"
            ),
            None
        )

        if (
            not ready_condition
            or ready_condition.status != "True"
        ):
            issues.append(
                DetectedIssue(
                    source="Kubernetes",
                    resource_name=node.metadata.name,
                    namespace=None,
                    issue_type="NotReady",
                    severity="CRITICAL",
                    description=(
                        f"Node {node.metadata.name} is not Ready. "
                        f"Reason: "
                        f"{ready_condition.reason if ready_condition else 'Ready condition missing'}."
                    )
                )
            )

    # 4. Detect Kubernetes warning events
    events = core_api.list_namespaced_event(
        namespace=namespace
    )

    for event in events.items:

        if event.type != "Warning":
            continue

        involved_object = event.involved_object

        resource_name = (
            involved_object.name
            if involved_object
            else "unknown"
        )

        reason = event.reason or "UnknownWarning"

        issues.append(
            DetectedIssue(
                source="Kubernetes",
                resource_name=resource_name,
                namespace=namespace,
                issue_type=f"WarningEvent:{reason}",
                severity="MEDIUM",
                description=(
                    f"Kubernetes warning event for "
                    f"{resource_name}. "
                    f"Reason: {reason}. "
                    f"Message: "
                    f"{event.message or 'No details available'}"
                )
            )
        )

    # 5. Return detection results
    return {
        "namespace": namespace,
        "total_issues": len(issues),
        "issues": [
            issue.model_dump(mode="json")
            for issue in issues
        ]
    }

