
from agents.orchestrator import AgentOrchestrator
from agents.models import AgentState


def sample_agent(payload):
    return {
        "message": "Dummy agent executed successfully",
        "received_payload": payload
    }


def test_agent_registration():
    orchestrator = AgentOrchestrator()
    orchestrator.register_agent("test_agent", sample_agent)

    assert "test_agent" in orchestrator.get_registered_agents()


def test_agent_execution():
    orchestrator = AgentOrchestrator()
    orchestrator.register_agent("test_agent", sample_agent)

    execution = orchestrator.execute_agent(
        "test_agent",
        "Test execution",
        {"environment": "test"}
    )

    assert execution.status == AgentState.COMPLETED
    assert execution.result["message"] == (
        "Dummy agent executed successfully"
    )


def test_unknown_agent():
    orchestrator = AgentOrchestrator()

    execution = orchestrator.execute_agent(
        "unknown_agent",
        "Test execution"
    )

    assert execution.status == AgentState.FAILED

