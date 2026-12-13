from datetime import UTC, date, datetime
from pathlib import Path

from dynamic_mlops.domain.artifacts_core.models import ArtifactsInput, ArtifactType
from dynamic_mlops.domain.dataset_core.base import TabularSourceReaderBase
from dynamic_mlops.domain.dataset_core.dto import DatasetSaveRequest
from dynamic_mlops.domain.models.metadata import (
    ExecutionStatus,
    PipelineContext,
    TaskExecutionResult,
)
from dynamic_mlops.domain.tasks.base import TaskBase


class CsvIngestor(TaskBase):
    """A task for ingesting data from a CSV source via a configured reader port."""

    name = "csv_data_ingestor"

    def __init__(
        self,
        data_path: Path,
        source_reader: TabularSourceReaderBase,
    ) -> None:
        super().__init__()
        self.data_path = data_path
        self.source_reader = source_reader

    def execute(self, context: PipelineContext) -> TaskExecutionResult:
        """Read a CSV source, persist it via DatasetManager, and register it as an artifact."""
        metadata = self._prepare_metadata(context, self.name)
        try:
            if context.dataset_manager is None:
                raise RuntimeError(
                    "DatasetManager is not initialized in PipelineContext."
                )
            if context.artifact_manager is None:
                raise RuntimeError(
                    "ArtifactManager is not initialized in PipelineContext."
                )

            dataset = self.source_reader.read_source(
                self.data_path, source_format="csv"
            )

            save_request = DatasetSaveRequest(
                dataset_layer="raw",
                dataset_name=context.dataset_id,
                execution_date=date.today(),
                pipeline_run_id=context.pipeline_run_id,
                version="1.0",
            )

            dataset_path = context.dataset_manager.save_dataset(
                dataset=dataset,
                request=save_request,
            )

            artifact_input = ArtifactsInput(
                stage_name="data_ingestion",
                task_name=self.name,
                artifact_name=context.dataset_id,
                artifact_type=ArtifactType.DATASET,
                artifact_path=str(dataset_path),
                pipeline_run_id=context.pipeline_run_id,
                created_at=datetime.now(UTC),
                metadata={
                    "dataset_id": context.dataset_id,
                    "dataset_layer": save_request.dataset_layer,
                    "version": save_request.version,
                    "format": save_request.format,
                },
            )
            artifact_output = context.artifact_manager.register_artifact(artifact_input)

            metadata.status = ExecutionStatus.COMPLETED
            metadata.end_at = datetime.now(UTC)

            return TaskExecutionResult(
                metadata=metadata,
                output={"dataset_path": str(dataset_path)},
                artifacts={"dataset_id": artifact_output.artifact_id},
            )
        except Exception as e:
            metadata.status = ExecutionStatus.FAILED
            metadata.error_message = str(e)
            metadata.end_at = datetime.now(UTC)
            raise
