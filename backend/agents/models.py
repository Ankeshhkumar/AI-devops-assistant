
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class AgentState(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"


class AgentStatus(BaseModel):
    agent_name: str
    enabled: bool = True
    status: AgentState = AgentState.PENDING


class AgentTask(BaseModel):
    task_id: str = Field(default_factory=lambda: str(uuid4()))
    task_type: str
    description: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class DetectedIssue(BaseModel):
    issue_id: str = Field(default_factory=lambda: str(uuid4()))
    source: str
    resource_name: str
    namespace: Optional[str] = None
    issue_type: str
    severity: str = "MEDIUM"
    description: str
    detected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class DiagnosticResult(BaseModel):
    issue_id: str
    root_cause: Optional[str] = None
    findings: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class RemediationPlan(BaseModel):
    plan_id: str = Field(default_factory=lambda: str(uuid4()))
    issue_id: str
    proposed_action: str
    risk_level: str = "MEDIUM"
    requires_approval: bool = True
    approved: bool = False


class AgentExecution(BaseModel):
    execution_id: str = Field(default_factory=lambda: str(uuid4()))
    agent_name: str
    task: str
    status: AgentState = AgentState.PENDING
    result: dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    started_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    completed_at: Optional[datetime] = None

