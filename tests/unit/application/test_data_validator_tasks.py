from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from dynamic_mlops.application.tasks.data_validators import (
    DataTypeValidator,
    MissingValueValidator,
)
from dynamic_mlops.domain.artifacts_core.models import ArtifactsInput, ArtifactType
from dynamic_mlops.domain.dataset_core.dto import (
    ColumnMissingStats,
    DatasetSaveRequest,
)
from dynamic_mlops.domain.models.metadata import (
    BaseMetaData,
    ExecutionStatus,
    PipelineContext,
    TaskExecutionResult,
)
from tests.fakes import (
    FakeArtifactManager,
    FakeDatasetManager,
    FakeReportWriter,
    FakeTabularProfiler,
)


def _seed_ingested_dataset(
    context: PipelineContext,
    fake_dataset_manager: FakeDatasetManager,
    fake_artifact_manager: FakeArtifactManager,
) -> None:
    saved_path = fake_dataset_manager.save_dataset(
        dataset={"dummy": True},
        request=DatasetSaveRequest(
            dataset_layer="raw",
            dataset_name=context.dataset_id,
            execution_date=date(2026, 12, 5),
            pipeline_run_id=context.pipeline_run_id,
        ),
    )
    artifact = fake_artifact_manager.register_artifact(
        ArtifactsInput(
            stage_name="data_ingestion",
            task_name="csv_data_ingestor",
            artifact_name=context.dataset_id,
            artifact_type=ArtifactType.DATASET,
            artifact_path=str(saved_path),
            pipeline_run_id=context.pipeline_run_id,
            created_at=datetime.now(UTC),
        )
    )
    context.task_results["csv_data_ingestor"] = TaskExecutionResult(
        metadata=BaseMetaData(
            pipeline_run_id=context.pipeline_run_id,
            name="csv_data_ingestor",
            status=ExecutionStatus.COMPLETED,
        ),
        artifacts={"dataset_id": artifact.artifact_id},
    )


@pytest.mark.unit
def test_missing_value_validator_passes_and_registers_report(
    tmp_path: Path,
    pipeline_context: PipelineContext,
    fake_dataset_manager: FakeDatasetManager,
    fake_artifact_manager: FakeArtifactManager,
) -> None:
    _seed_ingested_dataset(
        pipeline_context, fake_dataset_manager, fake_artifact_manager
    )
    profiler = FakeTabularProfiler(
        missing_stats={
            "Age": ColumnMissingStats(missing_count=1, total_count=10),
            "EmptyTableCol": ColumnMissingStats(missing_count=0, total_count=0),
        }
    )
    writer = FakeReportWriter(tmp_path)
    task = MissingValueValidator(
        missing_percentage=15.0,
        profiler=profiler,
        report_writer=writer,
    )

    result = task.execute(pipeline_context)

    assert result.metadata.status == ExecutionStatus.COMPLETED
    assert result.artifacts is not None
    report_artifact = fake_artifact_manager.get_artifact(
        result.artifacts["validation_report_id"]
    )
    assert report_artifact is not None
    assert report_artifact.artifact_type == ArtifactType.REPORT
    assert "missing_value_validator_report" in writer.reports


@pytest.mark.unit
def test_missing_value_validator_raises_when_threshold_exceeded(
    tmp_path: Path,
    pipeline_context: PipelineContext,
    fake_dataset_manager: FakeDatasetManager,
    fake_artifact_manager: FakeArtifactManager,
) -> None:
    _seed_ingested_dataset(
        pipeline_context, fake_dataset_manager, fake_artifact_manager
    )
    profiler = FakeTabularProfiler(
        missing_stats={"Cabin": ColumnMissingStats(missing_count=8, total_count=10)}
    )
    task = MissingValueValidator(
        missing_percentage=50.0,
        profiler=profiler,
        report_writer=FakeReportWriter(tmp_path),
    )

    with pytest.raises(ValueError, match="exceeds the threshold"):
        task.execute(pipeline_context)


@pytest.mark.unit
def test_data_type_validator_passes_and_skips_missing_config_column(
    tmp_path: Path,
    pipeline_context: PipelineContext,
    fake_dataset_manager: FakeDatasetManager,
    fake_artifact_manager: FakeArtifactManager,
) -> None:
    _seed_ingested_dataset(
        pipeline_context, fake_dataset_manager, fake_artifact_manager
    )
    profiler = FakeTabularProfiler(column_types={"PassengerId": "int", "Sex": "str"})
    writer = FakeReportWriter(tmp_path)
    task = DataTypeValidator(
        column_config={"PassengerId": "int", "Sex": "str", "ExtraCol": "float"},
        profiler=profiler,
        report_writer=writer,
    )

    result = task.execute(pipeline_context)

    assert result.metadata.status == ExecutionStatus.COMPLETED
    report = writer.reports["data_type_validator_report"]
    results = report["results"]
    assert isinstance(results, dict)
    assert "ExtraCol" not in results


@pytest.mark.unit
def test_data_type_validator_raises_on_type_mismatch(
    tmp_path: Path,
    pipeline_context: PipelineContext,
    fake_dataset_manager: FakeDatasetManager,
    fake_artifact_manager: FakeArtifactManager,
) -> None:
    _seed_ingested_dataset(
        pipeline_context, fake_dataset_manager, fake_artifact_manager
    )
    profiler = FakeTabularProfiler(column_types={"Name": "str"})
    task = DataTypeValidator(
        column_config={"Name": "int"},
        profiler=profiler,
        report_writer=FakeReportWriter(tmp_path),
    )

    with pytest.raises(TypeError, match="expected type int"):
        task.execute(pipeline_context)


@pytest.mark.unit
def test_validators_fail_cleanly_when_context_or_upstream_artifact_missing(
    tmp_path: Path,
    pipeline_context: PipelineContext,
) -> None:
    task = MissingValueValidator(
        missing_percentage=10.0,
        profiler=FakeTabularProfiler(),
        report_writer=FakeReportWriter(tmp_path),
    )

    with pytest.raises(ValueError, match="csv_data_ingestor"):
        task.execute(pipeline_context)

    pipeline_context.task_results["csv_data_ingestor"] = TaskExecutionResult(
        metadata=BaseMetaData(
            pipeline_run_id="run-123",
            name="csv_data_ingestor",
            status=ExecutionStatus.COMPLETED,
        ),
        artifacts=None,
    )
    with pytest.raises(ValueError, match="missing 'dataset_id'"):
        task.execute(pipeline_context)

    pipeline_context.task_results["csv_data_ingestor"].artifacts = {
        "dataset_id": "nonexistent-id"
    }
    with pytest.raises(FileNotFoundError, match="nonexistent-id"):
        task.execute(pipeline_context)
