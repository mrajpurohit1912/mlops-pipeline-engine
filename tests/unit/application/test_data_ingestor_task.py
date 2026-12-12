from pathlib import Path

import pytest

from dynamic_mlops.application.tasks.data_ingestor import CsvIngestor
from dynamic_mlops.domain.artifacts_core.models import ArtifactType
from dynamic_mlops.domain.models.metadata import ExecutionStatus, PipelineContext
from tests.fakes import (
    FakeArtifactManager,
    FakeDatasetManager,
    FakeTabularSourceReader,
)


@pytest.mark.unit
def test_csv_ingestor_reads_saves_and_registers_dataset_artifact(
    tmp_path: Path,
    pipeline_context: PipelineContext,
    fake_dataset_manager: FakeDatasetManager,
    fake_artifact_manager: FakeArtifactManager,
) -> None:
    payload = [{"PassengerId": 1, "Survived": 0}]
    reader = FakeTabularSourceReader(dataset=payload)
    csv_path = tmp_path / "titanic.csv"
    task = CsvIngestor(data_path=csv_path, source_reader=reader)

    result = task.execute(pipeline_context)

    assert result.metadata.status == ExecutionStatus.COMPLETED
    assert result.metadata.end_at is not None
    assert reader.calls == [(csv_path, "csv")]
    assert len(fake_dataset_manager.requests) == 1
    assert fake_dataset_manager.requests[0].dataset_layer == "raw"
    assert fake_dataset_manager.requests[0].dataset_name == "dataset_id_titanic"
    assert result.artifacts is not None
    artifact_id = result.artifacts["dataset_id"]
    stored_artifact = fake_artifact_manager.get_artifact(artifact_id)
    assert stored_artifact is not None
    assert stored_artifact.artifact_type == ArtifactType.DATASET
    assert result.output == {"dataset_path": stored_artifact.artifact_path}


@pytest.mark.unit
def test_csv_ingestor_requires_managers_in_context(tmp_path: Path) -> None:
    task = CsvIngestor(
        data_path=tmp_path / "titanic.csv",
        source_reader=FakeTabularSourceReader(),
    )

    no_dataset_mgr_ctx = PipelineContext(
        pipeline_run_id="run-1",
        dataset_id="ds-1",
        artifact_manager=FakeArtifactManager(),
        dataset_manager=None,
    )
    with pytest.raises(RuntimeError, match="DatasetManager"):
        task.execute(no_dataset_mgr_ctx)

    no_artifact_mgr_ctx = PipelineContext(
        pipeline_run_id="run-1",
        dataset_id="ds-1",
        artifact_manager=None,
        dataset_manager=FakeDatasetManager(tmp_path),
    )
    with pytest.raises(RuntimeError, match="ArtifactManager"):
        task.execute(no_artifact_mgr_ctx)


@pytest.mark.unit
def test_csv_ingestor_propagates_reader_errors(
    tmp_path: Path,
    pipeline_context: PipelineContext,
) -> None:
    reader = FakeTabularSourceReader(error=FileNotFoundError("missing csv"))
    task = CsvIngestor(data_path=tmp_path / "missing.csv", source_reader=reader)

    with pytest.raises(FileNotFoundError, match="missing csv"):
        task.execute(pipeline_context)
