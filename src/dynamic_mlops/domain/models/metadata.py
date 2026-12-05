from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from dynamic_mlops.domain.artifacts_core.base import ArtifactManagerBase
from dynamic_mlops.domain.dataset_core.base import DatasetManagerBase


class ExecutionStatus(StrEnum):
    """
    Status of the execution
    """

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class BaseMetaData(BaseModel):
    """
    Base Metadata model for tracking and maintaining the execution status
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    pipeline_run_id: str
    name: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    started_at: datetime | None = None
    end_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    error_message: str | None = None


class TaskExecutionResult(BaseModel):
    """
    Model for tracking the execution result of a task or stage
    """

    metadata: BaseMetaData
    output: dict[str, object] | None = None
    artifacts: dict[str, str] | None = None


class StageExecutionResult(BaseModel):
    metadata: BaseMetaData
    task_results: dict[str, TaskExecutionResult] = Field(default_factory=dict)


class PipelineExecutionResult(BaseModel):
    pipeline_run_id: str
    stages: dict[str, StageExecutionResult]


class PipelineContext(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")

    pipeline_run_id: str
    dataset_id: str
    stage_results: dict[str, StageExecutionResult] = Field(default_factory=dict)
    task_results: dict[str, TaskExecutionResult] = Field(default_factory=dict)
    artifact_manager: ArtifactManagerBase | None = None
    dataset_manager: DatasetManagerBase | None = None
