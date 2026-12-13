
import json
from unittest.mock import patch, MagicMock

import pytest

from agents.reasoning.kubernetes_reasoner import (
    reason_about_kubernetes_issue,
)


def make_payload():
    return {
        "resource_name": "test-pod",
        "namespace": "default",
        "resource_type": "pod",
        "findings": [
            "Container backend is waiting: CrashLoopBackOff"
        ],
        "evidence": [
            "Restart count: 5",
            "Pod phase: Running",
        ],
    }


def make_llm_response(content):
    response = MagicMock()
    response.choices[0].message.content = content
    return response


def make_rag_chunks():
    return [
        {
            "title": "Kubernetes Troubleshooting",
            "section": "CrashLoopBackOff",
            "source_file": "kubernetes-guide.pdf",
            "source_urls": [],
            "similarity": 0.89,
            "content": "Check container logs and application configuration.",
        }
    ]


def make_reasoning_json():
    return {
        "likely_root_cause": "Possible application startup failure",
        "explanation": "The container has restarted repeatedly.",
        "recommended_actions": [
            "Review container logs",
            "Check application configuration",
        ],
        "risk_level": "MEDIUM",
        "confidence": 0.85,
        "evidence_citations": [1],
    }


def test_reasoning_agent_success():
    expected = make_reasoning_json()

    with (
        patch(
            "agents.reasoning.kubernetes_reasoner.search_documents",
            return_value=make_rag_chunks(),
        ),
        patch(
            "agents.reasoning.kubernetes_reasoner.client"
        ) as mock_client,
    ):
        mock_client.chat.completions.create.return_value = (
            make_llm_response(json.dumps(expected))
        )

        result = reason_about_kubernetes_issue(make_payload())

        assert result["resource_name"] == "test-pod"
        assert result["namespace"] == "default"
        assert result["reasoning"]["risk_level"] == "MEDIUM"
        assert result["reasoning"]["confidence"] == 0.85
        assert len(result["sources"]) == 1
        assert result["human_approval_required"] is True
        assert result["remediation_executed"] is False


def test_reasoning_agent_missing_resource_name():
    with pytest.raises(ValueError, match="resource_name is required"):
        reason_about_kubernetes_issue({})


def test_reasoning_agent_invalid_json():
    with (
        patch(
            "agents.reasoning.kubernetes_reasoner.search_documents",
            return_value=make_rag_chunks(),
        ),
        patch(
            "agents.reasoning.kubernetes_reasoner.client"
        ) as mock_client,
    ):
        mock_client.chat.completions.create.return_value = (
            make_llm_response("This is not valid JSON")
        )

        with pytest.raises(RuntimeError, match="valid JSON"):
            reason_about_kubernetes_issue(make_payload())


def test_reasoning_agent_invalid_confidence():
    result = make_reasoning_json()
    result["confidence"] = 1.5

    with (
        patch(
            "agents.reasoning.kubernetes_reasoner.search_documents",
            return_value=make_rag_chunks(),
        ),
        patch(
            "agents.reasoning.kubernetes_reasoner.client"
        ) as mock_client,
    ):
        mock_client.chat.completions.create.return_value = (
            make_llm_response(json.dumps(result))
        )

        with pytest.raises(RuntimeError, match="between 0 and 1"):
            reason_about_kubernetes_issue(make_payload())


def test_reasoning_agent_invalid_citation():
    result = make_reasoning_json()
    result["evidence_citations"] = [99]

    with (
        patch(
            "agents.reasoning.kubernetes_reasoner.search_documents",
            return_value=make_rag_chunks(),
        ),
        patch(
            "agents.reasoning.kubernetes_reasoner.client"
        ) as mock_client,
    ):
        mock_client.chat.completions.create.return_value = (
            make_llm_response(json.dumps(result))
        )

        with pytest.raises(RuntimeError, match="invalid evidence citations"):
            reason_about_kubernetes_issue(make_payload())


def test_reasoning_agent_invalid_risk_level():
    result = make_reasoning_json()
    result["risk_level"] = "CRITICAL"

    with (
        patch(
            "agents.reasoning.kubernetes_reasoner.search_documents",
            return_value=make_rag_chunks(),
        ),
        patch(
            "agents.reasoning.kubernetes_reasoner.client"
        ) as mock_client,
    ):
        mock_client.chat.completions.create.return_value = (
            make_llm_response(json.dumps(result))
        )

        with pytest.raises(RuntimeError, match="Invalid risk_level"):
            reason_about_kubernetes_issue(make_payload())

