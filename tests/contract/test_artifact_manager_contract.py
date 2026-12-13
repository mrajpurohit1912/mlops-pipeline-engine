from datetime import UTC, datetime
from pathlib import Path

import pytest

from dynamic_mlops.domain.artifacts_core.base import ArtifactManagerBase
from dynamic_mlops.domain.artifacts_core.models import ArtifactsInput, ArtifactType
from dynamic_mlops.infrastructure.artifacts_manager.artifact_manager import (
    ArtifactManager,
)
from dynamic_mlops.infrastructure.artifacts_manager.store.local_store import (
    LocalStore,
)


@pytest.mark.contract
def test_local_artifact_manager_registers_and_retrieves_artifacts(
    tmp_path: Path,
) -> None:
    manager = ArtifactManager(store_type="local", tracking_uri=str(tmp_path))
    assert isinstance(manager, ArtifactManagerBase)

    artifact_input = ArtifactsInput(
        stage_name="data_ingestion",
        task_name="csv_data_ingestor",
        artifact_name="titanic",
        artifact_type=ArtifactType.DATASET,
        artifact_path=str(tmp_path / "titanic.parquet"),
        pipeline_run_id="run-1",
        created_at=datetime.now(UTC),
        metadata={"rows": 10},
    )

    registered = manager.register_artifact(artifact_input)
    retrieved = manager.get_artifact(registered.artifact_id)

    assert retrieved is not None
    assert retrieved.artifact_id == registered.artifact_id
    assert retrieved.artifact_name == "titanic"
    assert retrieved.metadata == {"rows": 10}
    assert manager.get_artifact("missing-id") is None


@pytest.mark.contract
def test_local_store_handles_corrupted_db_gracefully(tmp_path: Path) -> None:
    store = LocalStore(str(tmp_path))
    db_file = tmp_path / "artifacts.json"
    db_file.write_text("{corrupt json", encoding="utf-8")

    assert store.get_artifact("any-id") is None


@pytest.mark.contract
def test_artifact_manager_rejects_unsupported_store(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unsupported store type"):
        ArtifactManager(store_type="s3", tracking_uri=str(tmp_path))
