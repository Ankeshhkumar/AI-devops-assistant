
from typing import Any

from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException

from agents.config import KUBERNETES_NAMESPACE


def load_kubernetes_config():
    """Load in-cluster configuration or local kubeconfig."""
    try:
        config.load_incluster_config()
    except ConfigException:
        config.load_kube_config()


def verify_kubernetes_deployment(
    payload: dict[str, Any] | None = None
):
    """
    Read-only verification of a Kubernetes deployment.

    Checks:
    - Desired and available replicas
    - Deployment readiness
    - Pod readiness and phase
    - Container restart counts
    - Recent warning events
    """

    payload = payload or {}

    deployment_name = payload.get("deployment_name")
    namespace = payload.get(
        "namespace",
        KUBERNETES_NAMESPACE
    )

    if not isinstance(deployment_name, str) or not deployment_name.strip():
        raise ValueError("A valid deployment_name is required.")

    if not isinstance(namespace, str) or not namespace.strip():
        raise ValueError("A valid namespace is required.")

    deployment_name = deployment_name.strip()
    namespace = namespace.strip()

    load_kubernetes_config()

    apps_api = client.AppsV1Api()
    core_api = client.CoreV1Api()

    deployment = apps_api.read_namespaced_deployment(
        name=deployment_name,
        namespace=namespace
    )

    spec = deployment.spec
    status = deployment.status

    desired_replicas = spec.replicas or 0
    available_replicas = status.available_replicas or 0
    ready_replicas = status.ready_replicas or 0
    updated_replicas = status.updated_replicas or 0

    deployment_healthy = (
        available_replicas == desired_replicas
        and ready_replicas == desired_replicas
        and updated_replicas == desired_replicas
    )

    label_selector = (
        deployment.spec.selector.match_labels or {}
    )

    if not label_selector:
        raise ValueError(
            "Deployment has no matchLabels selector; "
            "safe pod verification is not possible."
        )

    selector = ",".join(
        f"{key}={value}"
        for key, value in label_selector.items()
    )

    pods = core_api.list_namespaced_pod(
        namespace=namespace,
        label_selector=selector
    ).items

    pod_results = []
    total_restarts = 0

    for pod in pods:
        container_statuses = (
            pod.status.container_statuses or []
        )

        container_results = []

        for container in container_statuses:
            restart_count = container.restart_count or 0
            total_restarts += restart_count

            container_results.append({
                "name": container.name,
                "ready": container.ready,
                "restart_count": restart_count,
                "state": (
                    "RUNNING"
                    if container.state and container.state.running
                    else "WAITING"
                    if container.state and container.state.waiting
                    else "TERMINATED"
                    if container.state and container.state.terminated
                    else "UNKNOWN"
                ),
                "reason": (
                    container.state.waiting.reason
                    if container.state and container.state.waiting
                    else None
                ),
            })

        pod_ready = (
            pod.status.phase == "Running"
            and all(item["ready"] for item in container_results)
            and bool(container_results)
        )

        pod_results.append({
            "pod_name": pod.metadata.name,
            "phase": pod.status.phase,
            "ready": pod_ready,
            "restart_count": sum(
                item["restart_count"]
                for item in container_results
            ),
            "containers": container_results,
        })

    warning_events = core_api.list_namespaced_event(
        namespace=namespace,
        field_selector="type=Warning"
    ).items

    relevant_warnings = []

    for event in warning_events:
        involved_object = event.involved_object

        if (
            involved_object
            and involved_object.kind == "Pod"
            and involved_object.name
            in {pod["pod_name"] for pod in pod_results}
        ):
            relevant_warnings.append({
                "reason": event.reason,
                "message": event.message,
                "count": event.count,
                "last_timestamp": (
                    event.last_timestamp.isoformat()
                    if event.last_timestamp
                    else None
                ),
            })

    all_pods_healthy = (
        len(pod_results) >= desired_replicas
        and all(pod["ready"] for pod in pod_results)
    )

    if deployment_healthy and all_pods_healthy:
        verification_status = "HEALTHY"
    elif available_replicas > 0 or any(
        pod["ready"] for pod in pod_results
    ):
        verification_status = "DEGRADED"
    else:
        verification_status = "FAILED"

    return {
        "deployment_name": deployment_name,
        "namespace": namespace,
        "verification_status": verification_status,
        "deployment": {
            "desired_replicas": desired_replicas,
            "available_replicas": available_replicas,
            "ready_replicas": ready_replicas,
            "updated_replicas": updated_replicas,
            "healthy": deployment_healthy,
        },
        "pods": pod_results,
        "total_pod_count": len(pod_results),
        "total_container_restarts": total_restarts,
        "warning_events": relevant_warnings,
        "warning_event_count": len(relevant_warnings),
        "remediation_executed": False,
    }

