import json
from pathlib import Path

import polars as pl
import pytest
import yaml

from dynamic_mlops.bootstrap.app_config import Config
from dynamic_mlops.bootstrap.container import ApplicationContainer
from dynamic_mlops.domain.models.metadata import ExecutionStatus


def _isolated_config(tmp_path: Path) -> Config:
    return Config(
        ROOT_PATH=tmp_path,
        LOCAL_DATA_ROOT_PATH=tmp_path / "data",
        LOCAL_DATA_RAW_PATH=tmp_path / "data" / "raw",
        LOCAL_DATA_PROCESSED_PATH=tmp_path / "data" / "processed",
        LOCAL_ARTIFACTS_ROOT_PATH=tmp_path / "artifacts",
        DATASTORAGE_ARTIFACT_BASE_PATH=tmp_path / "datastorage_artifacts",
    )


@pytest.mark.integration
def test_real_polars_ingestion_and_validation_pipeline(tmp_path: Path) -> None:
    csv_path = tmp_path / "sample.csv"
    pl.DataFrame(
        {
            "PassengerId": [1, 2, 3],
            "Age": [22.0, 38.0, None],
            "Sex": ["male", "female", "female"],
        }
    ).write_csv(csv_path)

    input_cfg_path = tmp_path / "tabular_classification_pipeline.yaml"
    default_cfg_path = tmp_path / "base.yaml"

    input_cfg = {
        "environment": "dev",
        "data": {
            "name": "sample",
            "dataset_id": "sample_ds",
            "type": "csv",
            "path": str(csv_path),
            "include": "all",
            "target_column": "Sex",
        },
        "data_validation": {
            "missing_value_validation": {"missing_percentage": 50.0},
            "data_type_validation": {
                "columns": {
                    "col1": {"name": "PassengerId", "dtype": "int"},
                    "col2": {"name": "Age", "dtype": "float"},
                    "col3": {"name": "Sex", "dtype": "str"},
                }
            },
        },
    }
    default_cfg = {
        "stages": [
            {
                "enabled": True,
                "stage_name": "data_ingestion",
                "tasks": [{"enabled": True, "task_name": "csv_data_ingestor"}],
            },
            {
                "enabled": True,
                "stage_name": "data_validation",
                "tasks": [
                    {"enabled": True, "task_name": "missing_value_validator"},
                    {"enabled": True, "task_name": "data_type_validator"},
                ],
            },
        ]
    }
    input_cfg_path.write_text(yaml.safe_dump(input_cfg), encoding="utf-8")
    default_cfg_path.write_text(yaml.safe_dump(default_cfg), encoding="utf-8")

    config = _isolated_config(tmp_path)
    pipeline = ApplicationContainer(config).build_pipeline(
        input_cfg_path, default_cfg_path
    )

    result = pipeline.run(input_cfg_path, default_cfg_path)

    assert (
        result.stages["data_ingestion_stage"].metadata.status
        == ExecutionStatus.COMPLETED
    )
    assert (
        result.stages["data_validation_stage"].metadata.status
        == ExecutionStatus.COMPLETED
    )

    artifacts_db = json.loads(
        (config.LOCAL_ARTIFACTS_ROOT_PATH / "artifacts.json").read_text(
            encoding="utf-8"
        )
    )
    assert len(artifacts_db) == 3
    assert (
        config.LOCAL_ARTIFACTS_ROOT_PATH / "missing_value_validator_report.json"
    ).exists()
    assert (
        config.LOCAL_ARTIFACTS_ROOT_PATH / "data_type_validator_report.json"
    ).exists()
    parquet_files = list(config.DATASTORAGE_ARTIFACT_BASE_PATH.rglob("*.parquet"))
    assert len(parquet_files) == 1
