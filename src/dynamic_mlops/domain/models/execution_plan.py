from dataclasses import dataclass

from dynamic_mlops.domain.stages.base import StageBase


@dataclass(frozen=True)
class PipelineExecutionPlan:
    """Immutable execution plan produced by configuration and DAG generation."""

    stages: list[StageBase]
    dataset_id: str
