
import secrets
from typing import Any, Literal, Optional

from fastapi import APIRouter, HTTPException, Query, Header
from pydantic import BaseModel, Field

from agents.config import APPROVAL_API_TOKEN, APPROVAL_APPROVER_ID
from agents.orchestrator import orchestrator
from services.agent_history_service import (
    get_execution_by_id,
    get_execution_history,
)
from services.approval_service import (
    list_pending_approvals,
    record_approval_decision,
)


router = APIRouter(prefix="/agents", tags=["Agents"])


class AgentExecutionRequest(BaseModel):
    agent_name: str
    task: str
    payload: dict[str, Any] = Field(default_factory=dict)


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    reason: Optional[str] = Field(default=None, max_length=1000)


def verify_approval_token(authorization: Optional[str]):
    if not APPROVAL_API_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="Approval authentication is not configured.",
        )

    expected = f"Bearer {APPROVAL_API_TOKEN}"

    if not authorization or not secrets.compare_digest(
        authorization, expected
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing approval credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/")
def list_agents():
    """List all registered agents."""
    return {
        "registered_agents": orchestrator.get_registered_agents()
    }


@router.post("/execute")
def execute_agent(request: AgentExecutionRequest):
    """Execute a registered agent."""
    execution = orchestrator.execute_agent(
        agent_name=request.agent_name,
        task=request.task,
        payload=request.payload,
    )
    return execution


@router.get("/executions")
def list_executions(
    limit: int = Query(default=50, ge=1, le=500)
):
    """Retrieve recent agent execution history."""
    executions = get_execution_history(limit=limit)
    return {
        "total": len(executions),
        "executions": executions,
    }


@router.get("/executions/{execution_id}")
def get_execution(execution_id: str):
    """Retrieve a specific execution by ID."""
    execution = get_execution_by_id(execution_id)

    if execution is None:
        raise HTTPException(
            status_code=404,
            detail="Agent execution not found",
        )

    return execution


@router.get("/approvals")
def get_pending_approvals(
    limit: int = Query(default=50, ge=1, le=500),
    authorization: Optional[str] = Header(default=None),
):
    """List pending approvals. Requires approval authentication."""
    verify_approval_token(authorization)

    approvals = list_pending_approvals(limit=limit)

    return {
        "total": len(approvals),
        "approvals": approvals,
    }


@router.post("/approvals/{approval_id}/decision")
def decide_approval(
    approval_id: str,
    request: ApprovalDecisionRequest,
    authorization: Optional[str] = Header(default=None),
):
    """Approve or reject a pending request."""
    verify_approval_token(authorization)

    try:
        approval = record_approval_decision(
            approval_id=approval_id,
            decision=request.decision,
            decision_by=APPROVAL_APPROVER_ID,
            decision_reason=request.reason,
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to record approval decision.",
        )

    if approval is None:
        raise HTTPException(
            status_code=404,
            detail="Approval not found or it has already been decided.",
        )

    return {
        "message": "Approval decision recorded successfully.",
        "approval": approval,
    }

