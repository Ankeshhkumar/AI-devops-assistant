
import pytest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from agents.verification import kubernetes_verifier as verifier


def make_deployment(
    desired=2,
    available=2,
    ready=2,
    updated=2
):
    return SimpleNamespace(
        spec=SimpleNamespace(
            replicas=desired,
            selector=SimpleNamespace(
                match_labels={"app": "ai-backend"}
            )
        ),
        status=SimpleNamespace(
            available_replicas=available,
            ready_replicas=ready,
            updated_replicas=updated
        )
    )


def make_pod(name="ai-backend-test", ready=True, restarts=0):
    container = SimpleNamespace(
        name="backend",
        ready=ready,
        restart_count=restarts,
        state=SimpleNamespace(
            running=object() if ready else None,
            waiting=None if ready else SimpleNamespace(
                reason="CrashLoopBackOff"
            ),
            terminated=None
        )
    )

    return SimpleNamespace(
        metadata=SimpleNamespace(name=name),
        status=SimpleNamespace(
            phase="Running" if ready else "Pending",
            container_statuses=[container]
        )
    )


def setup_mock_apis(
    deployment,
    pods,
    warnings=None
):
    apps_api = MagicMock()
    apps_api.read_namespaced_deployment.return_value = deployment

    core_api = MagicMock()
    core_api.list_namespaced_pod.return_value = SimpleNamespace(
        items=pods
    )
    core_api.list_namespaced_event.return_value = SimpleNamespace(
        items=warnings or []
    )

    return apps_api, core_api


def test_healthy_deployment():
    deployment = make_deployment()
    pods = [
        make_pod("ai-backend-1"),
        make_pod("ai-backend-2")
    ]

    apps_api, core_api = setup_mock_apis(deployment, pods)

    with patch.object(verifier, "load_kubernetes_config"), \
         patch.object(
             verifier.client,
             "AppsV1Api",
             return_value=apps_api
         ), \
         patch.object(
             verifier.client,
             "CoreV1Api",
             return_value=core_api
         ):

        result = verifier.verify_kubernetes_deployment({
            "deployment_name": "ai-backend",
            "namespace": "default"
        })

    assert result["verification_status"] == "HEALTHY"
    assert result["deployment"]["healthy"] is True
    assert result["total_pod_count"] == 2
    assert result["total_container_restarts"] == 0
    assert result["remediation_executed"] is False


def test_degraded_deployment():
    deployment = make_deployment(
        desired=3,
        available=2,
        ready=2,
        updated=2
    )

    pods = [
        make_pod("ai-backend-1"),
        make_pod("ai-backend-2"),
        make_pod("ai-backend-3", ready=False)
    ]

    apps_api, core_api = setup_mock_apis(deployment, pods)

    with patch.object(verifier, "load_kubernetes_config"), \
         patch.object(
             verifier.client,
             "AppsV1Api",
             return_value=apps_api
         ), \
         patch.object(
             verifier.client,
             "CoreV1Api",
             return_value=core_api
         ):

        result = verifier.verify_kubernetes_deployment({
            "deployment_name": "ai-backend",
            "namespace": "default"
        })

    assert result["verification_status"] == "DEGRADED"
    assert result["deployment"]["healthy"] is False


def test_failed_deployment():
    deployment = make_deployment(
        desired=2,
        available=0,
        ready=0,
        updated=0
    )

    apps_api, core_api = setup_mock_apis(
        deployment,
        []
    )

    with patch.object(verifier, "load_kubernetes_config"), \
         patch.object(
             verifier.client,
             "AppsV1Api",
             return_value=apps_api
         ), \
         patch.object(
             verifier.client,
             "CoreV1Api",
             return_value=core_api
         ):

        result = verifier.verify_kubernetes_deployment({
            "deployment_name": "ai-backend",
            "namespace": "default"
        })

    assert result["verification_status"] == "FAILED"


def test_missing_deployment_name():
    with pytest.raises(ValueError):
        verifier.verify_kubernetes_deployment({
            "namespace": "default"
        })


def test_invalid_namespace():
    with pytest.raises(ValueError):
        verifier.verify_kubernetes_deployment({
            "deployment_name": "ai-backend",
            "namespace": ""
        })

