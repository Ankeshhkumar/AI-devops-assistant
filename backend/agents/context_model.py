from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class EvidenceObservation(BaseModel):
    observation_id: str = Field(default_factory=lambda: str(uuid4()))
    source: str
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    namespace: str | None = None
    resource_type: str | None = None
    resource_name: str | None = None
    signal: str
    value: Any = None
    unit: str | None = None
    status: str = "INFO"
    details: str | None = None


class FaultContextSnapshot(BaseModel):
    snapshot_id: str = Field(default_factory=lambda: str(uuid4()))
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    namespace: str
    resource_type: str
    resource_name: str
    fault_type: str
    observations: list[EvidenceObservation] = Field(default_factory=list)
    related_resources: list[dict[str, Any]] = Field(default_factory=list)
    collector_errors: list[dict[str, str]] = Field(default_factory=list)

    def add_observation(self, **values: Any) -> None:
        self.observations.append(EvidenceObservation(
            namespace=self.namespace, resource_type=self.resource_type,
            resource_name=self.resource_name, **values,
        ))

    def correlate(self) -> None:
        sources = sorted({item.source for item in self.observations})
        self.related_resources = [{
            "resource_type": self.resource_type,
            "resource_name": self.resource_name,
            "namespace": self.namespace,
            "sources": sources,
            "observation_count": len(self.observations),
        }]
