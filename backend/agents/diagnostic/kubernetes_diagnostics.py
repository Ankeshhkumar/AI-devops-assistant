
from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException

from agents.config import KUBERNETES_NAMESPACE


def load_kubernetes_config():
    """Load Kubernetes configuration for local or in-cluster execution."""
    try:
        config.load_incluster_config()
    except ConfigException:
        config.load_kube_config()


def diagnose_kubernetes_issue(payload=None):
    """
    Collect diagnostic evidence for a Kubernetes resource.

    Expected payload:
    {
        "namespace": "default",
        "resource_name": "ai-backend-pod",
        "resource_type": "pod"
    }
    """

    payload = payload or {}

    namespace = payload.get(
        "namespace",
        KUBERNETES_NAMESPACE
    )

    resource_name = payload.get("resource_name")
    resource_type = payload.get("resource_type", "pod").lower()

    if not resource_name:
        raise ValueError("resource_name is required")

    if resource_type not in ("pod", "deployment"):
        raise ValueError(
            "resource_type must be either 'pod' or 'deployment'"
        )

    load_kubernetes_config()

    core_api = client.CoreV1Api()
    apps_api = client.AppsV1Api()

    findings = []
    evidence = []
    root_cause = None

    # 1. Collect pod information and logs
    if resource_type == "pod":

        pod = core_api.read_namespaced_pod(
            name=resource_name,
            namespace=namespace
        )

        evidence.append(
            f"Pod name: {pod.metadata.name}"
        )

        evidence.append(
            f"Pod phase: {pod.status.phase}"
        )

        evidence.append(
            f"Node: {pod.spec.node_name or 'Not scheduled'}"
        )

        # Inspect container states
        container_statuses = (
            pod.status.container_statuses or []
        )

        for container in container_statuses:

            evidence.append(
                f"Container: {container.name}"
            )

            evidence.append(
                f"Restart count: {container.restart_count}"
            )

            state = container.state

            if state and state.waiting:
                reason = state.waiting.reason or "Unknown"

                findings.append(
                    f"Container {container.name} is waiting: {reason}"
                )

                if state.waiting.message:
                    evidence.append(
                        f"Waiting message: {state.waiting.message}"
                    )

                if reason in (
                    "CrashLoopBackOff",
                    "ImagePullBackOff",
                    "ErrImagePull",
                ):
                    root_cause = reason

            if state and state.terminated:
                terminated = state.terminated

                findings.append(
                    f"Container {container.name} terminated "
                    f"with exit code {terminated.exit_code}"
                )

                if terminated.reason:
                    evidence.append(
                        f"Termination reason: {terminated.reason}"
                    )

            if container.restart_count >= 3:
                findings.append(
                    f"Container {container.name} has restarted "
                    f"{container.restart_count} times"
                )

            # Retrieve recent container logs
            try:
                logs = core_api.read_namespaced_pod_log(
                    name=resource_name,
                    namespace=namespace,
                    container=container.name,
                    tail_lines=100,
                    timestamps=True
                )

                if logs:
                    evidence.append(
                        f"Recent logs for {container.name}:\n{logs}"
                    )
                else:
                    evidence.append(
                        f"No recent logs available for {container.name}"
                    )

            except client.exceptions.ApiException as exc:
                evidence.append(
                    f"Could not retrieve logs for {container.name}: "
                    f"{exc.reason}"
                )

        if not container_statuses:
            findings.append(
                "No container status information is currently available"
            )

    # 2. Collect deployment information
    elif resource_type == "deployment":

        deployment = apps_api.read_namespaced_deployment(
            name=resource_name,
            namespace=namespace
        )

        desired = (
            deployment.spec.replicas
            if deployment.spec and deployment.spec.replicas is not None
            else 0
        )

        available = (
            deployment.status.available_replicas
            if deployment.status
            and deployment.status.available_replicas is not None
            else 0
        )

        evidence.append(
            f"Deployment: {resource_name}"
        )

        evidence.append(
            f"Desired replicas: {desired}"
        )

        evidence.append(
            f"Available replicas: {available}"
        )

        if available < desired:
            findings.append(
                f"Deployment has {desired - available} unavailable replicas"
            )

            root_cause = "UnavailableReplicas"

        conditions = (
            deployment.status.conditions or []
            if deployment.status
            else []
        )

        for condition in conditions:
            evidence.append(
                f"Deployment condition: {condition.type}, "
                f"Status: {condition.status}, "
                f"Reason: {condition.reason or 'Unknown'}"
            )

    # 3. Collect related Kubernetes events
    try:
        events = core_api.list_namespaced_event(
            namespace=namespace,
            field_selector=f"involvedObject.name={resource_name}",
            limit=50
        )

        for event in events.items:

            event_details = (
                f"Type: {event.type}, "
                f"Reason: {event.reason}, "
                f"Message: {event.message}, "
                f"Count: {event.count}"
            )

            evidence.append(
                f"Kubernetes event: {event_details}"
            )

            if event.type == "Warning":
                findings.append(
                    f"Warning event: {event.reason} - {event.message}"
                )

                if root_cause is None:
                    root_cause = event.reason

    except client.exceptions.ApiException as exc:
        evidence.append(
            f"Could not retrieve Kubernetes events: {exc.reason}"
        )

    # 4. Build diagnostic result
    if not findings:
        findings.append(
            "No obvious issue identified from the collected information"
        )

    if root_cause is None:
        root_cause = "Requires further investigation"

    return {
        "resource_name": resource_name,
        "resource_type": resource_type,
        "namespace": namespace,
        "root_cause": root_cause,
        "findings": findings,
        "evidence": evidence,
        "confidence": 0.0
    }

