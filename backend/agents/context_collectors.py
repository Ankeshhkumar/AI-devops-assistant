import os
from typing import Any

import requests

from agents.context_model import FaultContextSnapshot
from agents.diagnostic.kubernetes_diagnostics import diagnose_kubernetes_issue


def collect_fault_context(
    issue: dict[str, Any],
    namespace: str = "default",
) -> dict[str, Any]:
    """Collect bounded, best-effort evidence for one detected fault."""
    resource_name = issue.get("resource_name")
    issue_namespace = issue.get("namespace") or namespace
    issue_type = issue.get("issue_type", "unknown")
    resource_type = (
        "deployment" if issue_type == "UnavailableReplicas" else "pod"
    )
    snapshot = FaultContextSnapshot(
        namespace=issue_namespace,
        resource_type=resource_type,
        resource_name=resource_name or "unknown",
        fault_type=issue_type,
    )

    if not resource_name:
        snapshot.collector_errors.append({
            "source": "kubernetes",
            "error": "Issue did not include a resource_name",
        })
        return snapshot.model_dump(mode="json")

    try:
        diagnostic = diagnose_kubernetes_issue({
            "resource_name": resource_name,
            "resource_type": resource_type,
            "namespace": issue_namespace,
        })
        for finding in diagnostic.get("findings", []):
            snapshot.add_observation(
                source="kubernetes",
                signal="finding",
                value=finding,
                status="WARNING",
            )
        for evidence in diagnostic.get("evidence", []):
            snapshot.add_observation(
                source="kubernetes",
                signal="evidence",
                value=evidence,
            )
    except Exception as exc:
        snapshot.collector_errors.append({
            "source": "kubernetes",
            "error": str(exc)[:500],
        })

    prometheus_url = os.getenv("PROMETHEUS_URL", "").rstrip("/")
    if prometheus_url:
        # Restrict label values to PromQL-safe quoting. This is a read-only API.
        safe_name = resource_name.replace("\\", "\\\\").replace('"', '\\"')
        queries = {
            "cpu_cores": f'sum(rate(container_cpu_usage_seconds_total{{namespace="{issue_namespace}",pod=~"{safe_name}.*"}}[5m]))',
            "memory_bytes": f'sum(container_memory_working_set_bytes{{namespace="{issue_namespace}",pod=~"{safe_name}.*"}})',
            "ready_replicas": f'kube_deployment_status_replicas_ready{{namespace="{issue_namespace}",deployment="{safe_name}"}}',
        }
        for signal, query in queries.items():
            try:
                response = requests.get(
                    f"{prometheus_url}/api/v1/query",
                    params={"query": query},
                    timeout=3,
                )
                response.raise_for_status()
                payload = response.json()
                if payload.get("status") != "success":
                    raise RuntimeError("Prometheus returned a non-success status")
                for item in payload.get("data", {}).get("result", []):
                    snapshot.add_observation(
                        source="prometheus",
                        signal=signal,
                        value=item.get("value", [None, None])[1],
                        unit="cores" if signal == "cpu_cores" else (
                            "bytes" if signal == "memory_bytes" else "replicas"
                        ),
                    )
            except Exception as exc:
                snapshot.collector_errors.append({
                    "source": "prometheus",
                    "error": f"{signal}: {str(exc)[:400]}",
                })

    # Optional external collectors are represented explicitly as unavailable
    # until their endpoint credentials/config are supplied. Never log tokens.
    for integration, env_var in (
        ("docker", "DOCKER_API_URL"),
        ("postgresql", "POSTGRES_DSN"),
        ("redis", "REDIS_URL"),
        ("rabbitmq", "RABBITMQ_API_URL"),
        ("argocd", "ARGOCD_API_URL"),
        ("github_actions", "GITHUB_API_TOKEN"),
    ):
        if os.getenv(env_var):
            snapshot.collector_errors.append({
                "source": integration,
                "error": "Endpoint is configured but this collector is not implemented yet",
            })

    snapshot.correlate()
    return snapshot.model_dump(mode="json")
