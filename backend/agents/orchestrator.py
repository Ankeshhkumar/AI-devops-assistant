
from datetime import datetime, timezone
from typing import Callable, Any
from agents.detection.kubernetes_detector import detect_kubernetes_issues
from agents.diagnostic.kubernetes_diagnostics import diagnose_kubernetes_issue
from agents.reasoning.kubernetes_reasoner import reason_about_kubernetes_issue
from agents.approval.policy_agent import evaluate_remediation_plan
from agents.workflow import run_self_healing_workflow

from agents.models import AgentExecution, AgentState
from services.agent_history_service import (
    save_execution,
    update_execution,
)

from agents.verification.kubernetes_verifier import (
    verify_kubernetes_deployment,
)

class AgentOrchestrator:

    def __init__(self):
        self.agents: dict[str, Callable] = {}
        self.executions: dict[str, AgentExecution] = {}

    def register_agent(self, name: str, agent: Callable):
        if name in self.agents:
            raise ValueError(f"Agent already registered: {name}")

        self.agents[name] = agent

    def get_registered_agents(self):
        return list(self.agents.keys())

    def execute_agent(
        self,
        agent_name: str,
        task: str,
        payload: dict[str, Any] | None = None
    ) -> AgentExecution:

        execution = AgentExecution(
            agent_name=agent_name,
            task=task,
            status=AgentState.RUNNING
        )

        self.executions[execution.execution_id] = execution

        # Persist the execution before running the agent.
        save_execution(execution)

        try:
            agent = self.agents.get(agent_name)

            if agent is None:
                raise ValueError(
                    f"Agent not registered: {agent_name}"
                )

            result = agent(payload or {})

            execution.result = (
                result if isinstance(result, dict)
                else {"output": str(result)}
            )

            execution.status = AgentState.COMPLETED

        except Exception as exc:
            execution.status = AgentState.FAILED
            execution.error = str(exc)

        finally:
            execution.completed_at = datetime.now(timezone.utc)

            # Persist the final status and result.
            update_execution(execution)

        return execution

    def get_execution(self, execution_id: str):
        return self.executions.get(execution_id)


orchestrator = AgentOrchestrator()


def test_agent(payload):
    return {
        "message": "Test agent executed successfully",
        "received_payload": payload
    }


orchestrator.register_agent("test_agent", test_agent)

orchestrator.register_agent(
    "kubernetes_detection",
    detect_kubernetes_issues
)

orchestrator.register_agent(
    "kubernetes_diagnostics",
    diagnose_kubernetes_issue
)

orchestrator.register_agent(
    "kubernetes_reasoning",
    reason_about_kubernetes_issue
)

orchestrator.register_agent(
    "approval_policy",
    evaluate_remediation_plan
)

orchestrator.register_agent(
    "kubernetes_verification",
    verify_kubernetes_deployment
)

orchestrator.register_agent(
    "kubernetes_self_healing_workflow",
    run_self_healing_workflow
)
