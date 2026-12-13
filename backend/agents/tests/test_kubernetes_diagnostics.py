
from types import SimpleNamespace
from unittest.mock import patch

from agents.diagnostic.kubernetes_diagnostics import (
    diagnose_kubernetes_issue,
)


def make_pod():
    container = SimpleNamespace(
        name="backend",
        restart_count=5,
        state=SimpleNamespace(
            waiting=SimpleNamespace(
                reason="CrashLoopBackOff",
                message="Container keeps restarting",
            ),
            terminated=None,
        ),
    )

    return SimpleNamespace(
        metadata=SimpleNamespace(name="test-pod"),
        status=SimpleNamespace(
            phase="Running",
            container_statuses=[container],
        ),
        spec=SimpleNamespace(node_name="test-node"),
    )


def make_event():
    return SimpleNamespace(
        type="Warning",
        reason="BackOff",
        message="Back-off restarting failed container",
        count=3,
    )


def test_diagnose_pod():
    with (
        patch(
            "agents.diagnostic.kubernetes_diagnostics.load_kubernetes_config"
        ),
        patch(
            "agents.diagnostic.kubernetes_diagnostics.client.CoreV1Api"
        ) as mock_core,
        patch(
            "agents.diagnostic.kubernetes_diagnostics.client.AppsV1Api"
        ),
    ):
        mock_core.return_value.read_namespaced_pod.return_value = make_pod()

        mock_core.return_value.read_namespaced_pod_log.return_value = (
            "Simulated application error"
        )

        mock_core.return_value.list_namespaced_event.return_value.items = [
            make_event()
        ]

        result = diagnose_kubernetes_issue({
            "namespace": "default",
            "resource_name": "test-pod",
            "resource_type": "pod",
        })

        assert result["resource_name"] == "test-pod"
        assert result["root_cause"] == "CrashLoopBackOff"
        assert result["confidence"] == 0.0
        assert len(result["findings"]) > 0
        assert len(result["evidence"]) > 0


def test_diagnose_deployment():
    deployment = SimpleNamespace(
        metadata=SimpleNamespace(name="ai-backend"),
        spec=SimpleNamespace(replicas=3),
        status=SimpleNamespace(
            available_replicas=1,
            conditions=[],
        ),
    )

    with (
        patch(
            "agents.diagnostic.kubernetes_diagnostics.load_kubernetes_config"
        ),
        patch(
            "agents.diagnostic.kubernetes_diagnostics.client.CoreV1Api"
        ) as mock_core,
        patch(
            "agents.diagnostic.kubernetes_diagnostics.client.AppsV1Api"
        ) as mock_apps,
    ):
        mock_apps.return_value.read_namespaced_deployment.return_value = (
            deployment
        )

        mock_core.return_value.list_namespaced_event.return_value.items = []

        result = diagnose_kubernetes_issue({
            "namespace": "default",
            "resource_name": "ai-backend",
            "resource_type": "deployment",
        })

        assert result["root_cause"] == "UnavailableReplicas"
        assert any(
            "unavailable replicas" in finding
            for finding in result["findings"]
        )


def test_missing_resource_name():
    try:
        diagnose_kubernetes_issue({})
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "resource_name is required" in str(exc)


def test_invalid_resource_type():
    try:
        diagnose_kubernetes_issue({
            "resource_name": "test-resource",
            "resource_type": "service",
        })
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "resource_type must be either" in str(exc)

