
from types import SimpleNamespace
from unittest.mock import patch

from agents.detection.kubernetes_detector import detect_kubernetes_issues


def make_container_status(
    name="app",
    waiting_reason=None,
    restart_count=0,
):
    waiting = (
        SimpleNamespace(
            reason=waiting_reason,
            message="Simulated container failure",
        )
        if waiting_reason
        else None
    )

    return SimpleNamespace(
        name=name,
        restart_count=restart_count,
        state=SimpleNamespace(waiting=waiting),
    )


def make_pod(name, phase="Running", containers=None):
    return SimpleNamespace(
        metadata=SimpleNamespace(name=name),
        status=SimpleNamespace(
            phase=phase,
            container_statuses=containers or [],
        ),
    )


def make_deployment(name, desired=1, available=1):
    return SimpleNamespace(
        metadata=SimpleNamespace(name=name),
        spec=SimpleNamespace(replicas=desired),
        status=SimpleNamespace(available_replicas=available),
    )


def make_node(name, ready_status="True"):
    return SimpleNamespace(
        metadata=SimpleNamespace(name=name),
        status=SimpleNamespace(
            conditions=[
                SimpleNamespace(
                    type="Ready",
                    status=ready_status,
                    reason="SimulatedStatus",
                )
            ]
        ),
    )


def run_detector(pods=None, deployments=None, nodes=None, events=None):
    with (
        patch(
            "agents.detection.kubernetes_detector.load_kubernetes_config"
        ),
        patch(
            "agents.detection.kubernetes_detector.client.CoreV1Api"
        ) as mock_core,
        patch(
            "agents.detection.kubernetes_detector.client.AppsV1Api"
        ) as mock_apps,
    ):
        mock_core.return_value.list_namespaced_pod.return_value.items = (
            pods or []
        )
        mock_core.return_value.list_namespaced_event.return_value.items = (
            events or []
        )
        mock_core.return_value.list_node.return_value.items = nodes or []
        mock_apps.return_value.list_namespaced_deployment.return_value.items = (
            deployments or []
        )

        return detect_kubernetes_issues({"namespace": "default"})


def test_detect_crash_loop_backoff():
    result = run_detector(
        pods=[
            make_pod(
                "crash-pod",
                containers=[
                    make_container_status(
                        waiting_reason="CrashLoopBackOff"
                    )
                ],
            )
        ]
    )

    assert any(
        issue["issue_type"] == "CrashLoopBackOff"
        for issue in result["issues"]
    )


def test_detect_err_image_pull():
    result = run_detector(
        pods=[
            make_pod(
                "image-pod",
                containers=[
                    make_container_status(
                        waiting_reason="ErrImagePull"
                    )
                ],
            )
        ]
    )

    assert any(
        issue["issue_type"] == "ErrImagePull"
        for issue in result["issues"]
    )


def test_detect_failed_pod():
    result = run_detector(
        pods=[make_pod("failed-pod", phase="Failed")]
    )

    assert any(
        issue["issue_type"] == "Failed"
        for issue in result["issues"]
    )


def test_detect_high_container_restart_count():
    result = run_detector(
        pods=[
            make_pod(
                "restart-pod",
                containers=[
                    make_container_status(restart_count=5)
                ],
            )
        ]
    )

    assert any(
        issue["issue_type"] == "HighRestartCount"
        for issue in result["issues"]
    )


def test_detect_unavailable_replicas():
    result = run_detector(
        deployments=[
            make_deployment(
                "backend",
                desired=3,
                available=1,
            )
        ]
    )

    assert any(
        issue["issue_type"] == "UnavailableReplicas"
        for issue in result["issues"]
    )


def test_detect_not_ready_node():
    result = run_detector(
        nodes=[make_node("worker-1", ready_status="False")]
    )

    assert any(
        issue["issue_type"] == "NotReady"
        for issue in result["issues"]
    )


def test_healthy_cluster_returns_no_issues():
    result = run_detector(
        pods=[make_pod("healthy-pod")],
        deployments=[make_deployment("backend", 3, 3)],
        nodes=[make_node("control-plane", "True")],
    )

    assert result["total_issues"] == 0
    assert result["issues"] == []

def test_detect_kubernetes_warning_event():
    warning_event = SimpleNamespace(
        type="Warning",
        involved_object=SimpleNamespace(name="backend-pod"),
        reason="FailedMount",
        message="Unable to mount volume",
    )

    result = run_detector(events=[warning_event])

    assert any(
        issue["issue_type"] == "WarningEvent:FailedMount"
        for issue in result["issues"]
    )
