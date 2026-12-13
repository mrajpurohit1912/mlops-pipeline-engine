from pathlib import Path

import pytest

from dynamic_mlops.domain.models.metadata import PipelineContext
from tests.fakes import FakeArtifactManager, FakeDatasetManager


@pytest.fixture
def sample_input_config_dict() -> dict[str, object]:
    return {
        "environment": "dev",
        "data": {
            "name": "titanic",
            "dataset_id": "dataset_id_titanic",
            "type": "csv",
            "path": "data/raw/csv/titanic.csv",
            "include": "all",
            "target_column": "survived",
        },
        "data_validation": {
            "missing_value_validation": {"missing_percentage": 20.0},
            "data_type_validation": {
                "columns": {
                    "col1": {"name": "PassengerId", "dtype": "int"},
                    "col2": {"name": "Age", "dtype": "float"},
                    "col3": {"name": "Sex", "dtype": "str"},
                }
            },
        },
    }


@pytest.fixture
def sample_default_config_dict() -> dict[str, object]:
    return {
        "stages": [
            {
                "enabled": True,
                "stage_name": "data_ingestion",
                "tasks": [
                    {
                        "enabled": True,
                        "task_name": "csv_data_ingestor",
                        "params": {},
                    }
                ],
            },
            {
                "enabled": True,
                "stage_name": "data_validation",
                "tasks": [
                    {
                        "enabled": True,
                        "task_name": "missing_value_validator",
                        "params": {},
                    },
                    {
                        "enabled": True,
                        "task_name": "data_type_validator",
                        "params": {},
                    },
                ],
            },
        ]
    }


@pytest.fixture
def fake_artifact_manager() -> FakeArtifactManager:
    return FakeArtifactManager()


@pytest.fixture
def fake_dataset_manager(tmp_path: Path) -> FakeDatasetManager:
    return FakeDatasetManager(base_path=tmp_path / "datastorage_artifacts")


@pytest.fixture
def pipeline_context(
    fake_artifact_manager: FakeArtifactManager,
    fake_dataset_manager: FakeDatasetManager,
) -> PipelineContext:
    return PipelineContext(
        pipeline_run_id="run-123",
        dataset_id="dataset_id_titanic",
        artifact_manager=fake_artifact_manager,
        dataset_manager=fake_dataset_manager,
    )
