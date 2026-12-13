import logging
from datetime import UTC, datetime
from pathlib import Path

from dynamic_mlops.domain.artifacts_core.base import ReportWriterBase
from dynamic_mlops.domain.artifacts_core.models import ArtifactsInput, ArtifactType
from dynamic_mlops.domain.dataset_core.base import TabularProfilerBase
from dynamic_mlops.domain.models.metadata import (
    ExecutionStatus,
    PipelineContext,
    TaskExecutionResult,
)
from dynamic_mlops.domain.tasks.base import TaskBase

logger = logging.getLogger(__name__)


def _load_ingested_dataset(context: PipelineContext) -> object:
    """Resolve the ingested dataset artifact from context and load it via DatasetManager."""
    if context.artifact_manager is None:
        raise RuntimeError("ArtifactManager is not initialized in PipelineContext.")
    if context.dataset_manager is None:
        raise RuntimeError("DatasetManager is not initialized in PipelineContext.")

    ingestion_task_result = context.task_results.get("csv_data_ingestor")
    if ingestion_task_result is None:
        raise ValueError(
            "Ingestion task result 'csv_data_ingestor' not found in context."
        )

    if (
        not ingestion_task_result.artifacts
        or "dataset_id" not in ingestion_task_result.artifacts
    ):
        raise ValueError(
            "Ingestion task result 'csv_data_ingestor' is missing 'dataset_id' in artifacts."
        )

    dataset_artifact_id = ingestion_task_result.artifacts["dataset_id"]
    dataset_artifact = context.artifact_manager.get_artifact(dataset_artifact_id)
    if dataset_artifact is None:
        raise FileNotFoundError(
            f"Dataset artifact '{dataset_artifact_id}' was not found in artifact store."
        )

    return context.dataset_manager.load_dataset(Path(dataset_artifact.artifact_path))


def _save_and_register_report(
    context: PipelineContext,
    report_writer: ReportWriterBase,
    task_name: str,
    artifact_name: str,
    report: dict[str, object],
) -> str:
    """Persist a validation report via ReportWriterBase and register it as an artifact."""
    if context.artifact_manager is None:
        raise RuntimeError("ArtifactManager is not initialized in PipelineContext.")

    report_path = report_writer.write_json_report(
        report_name=f"{task_name}_report",
        payload=report,
    )

    artifact_input = ArtifactsInput(
        stage_name="data_validation",
        task_name=task_name,
        artifact_name=artifact_name,
        artifact_type=ArtifactType.REPORT,
        artifact_path=str(report_path),
        pipeline_run_id=context.pipeline_run_id,
        created_at=datetime.now(UTC),
    )
    artifact_output = context.artifact_manager.register_artifact(artifact_input)
    return artifact_output.artifact_id


class MissingValueValidator(TaskBase):
    """Validates that missing-value percentages per column stay within threshold."""

    name = "missing_value_validator"

    def __init__(
        self,
        missing_percentage: float,
        profiler: TabularProfilerBase,
        report_writer: ReportWriterBase,
    ) -> None:
        super().__init__()
        self.missing_percentage = missing_percentage
        self.profiler = profiler
        self.report_writer = report_writer

    def execute(self, context: PipelineContext) -> TaskExecutionResult:
        """Validate null percentages using TabularProfilerBase and register the report."""
        metadata = self._prepare_metadata(context, self.name)
        validation_results: dict[str, dict[str, int | float]] = {}
        validation_report: dict[str, object] = {
            "validation_type": "missing_value_validation",
            "results": validation_results,
        }
        try:
            dataset = _load_ingested_dataset(context)
            missing_stats = self.profiler.get_missing_stats(dataset)

            logger.info(
                f"Validating missing values with threshold: {self.missing_percentage}%"
            )
            for col, stats in missing_stats.items():
                missing_percent = (
                    (stats.missing_count / stats.total_count) * 100
                    if stats.total_count > 0
                    else 0.0
                )
                validation_results[col] = {
                    "missing_count": stats.missing_count,
                    "total_count": stats.total_count,
                    "missing_percent": missing_percent,
                }
                if missing_percent > self.missing_percentage:
                    raise ValueError(
                        f"Column '{col}' has {missing_percent:.2f}% missing values, "
                        f"which exceeds the threshold of {self.missing_percentage}%."
                    )
            logger.info("Missing value validation passed.")

            artifact_id = _save_and_register_report(
                context=context,
                report_writer=self.report_writer,
                task_name=self.name,
                artifact_name="missing_value_validation_report",
                report=validation_report,
            )

            metadata.status = ExecutionStatus.COMPLETED
            metadata.end_at = datetime.now(UTC)

            return TaskExecutionResult(
                metadata=metadata,
                artifacts={"validation_report_id": artifact_id},
            )
        except Exception as e:
            metadata.status = ExecutionStatus.FAILED
            metadata.error_message = str(e)
            metadata.end_at = datetime.now(UTC)
            raise


class DataTypeValidator(TaskBase):
    """Validates that column logical data types match the configured expectations."""

    name = "data_type_validator"

    def __init__(
        self,
        column_config: dict[str, str],
        profiler: TabularProfilerBase,
        report_writer: ReportWriterBase,
    ) -> None:
        super().__init__()
        self.column_config = column_config
        self.profiler = profiler
        self.report_writer = report_writer

    def execute(self, context: PipelineContext) -> TaskExecutionResult:
        """Validate column data types via TabularProfilerBase and register the report."""
        metadata = self._prepare_metadata(context, self.name)
        validation_results: dict[str, dict[str, str]] = {}
        validation_report: dict[str, object] = {
            "validation_type": "data_type_validation",
            "results": validation_results,
        }
        try:
            dataset = _load_ingested_dataset(context)
            actual_types = self.profiler.get_column_types(dataset)

            logger.info("Validating column data types.")
            for col_name, expected_type_str in self.column_config.items():
                if col_name not in actual_types:
                    logger.warning(
                        f"Column '{col_name}' from config not found in dataset. Skipping."
                    )
                    continue

                actual_type = actual_types[col_name]
                validation_results[col_name] = {
                    "actual_type": actual_type,
                    "expected_type": expected_type_str,
                }
                if actual_type != expected_type_str:
                    raise TypeError(
                        f"Column '{col_name}' has type {actual_type}, but expected "
                        f"type {expected_type_str}."
                    )
            logger.info("Data type validation passed.")

            artifact_id = _save_and_register_report(
                context=context,
                report_writer=self.report_writer,
                task_name=self.name,
                artifact_name="data_type_validation_report",
                report=validation_report,
            )

            metadata.status = ExecutionStatus.COMPLETED
            metadata.end_at = datetime.now(UTC)

            return TaskExecutionResult(
                metadata=metadata,
                artifacts={"validation_report_id": artifact_id},
            )
        except Exception as e:
            metadata.status = ExecutionStatus.FAILED
            metadata.error_message = str(e)
            metadata.end_at = datetime.now(UTC)
            raise
