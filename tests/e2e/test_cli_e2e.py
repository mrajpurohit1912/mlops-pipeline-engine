from pathlib import Path

import polars as pl
import pytest
import yaml

from dynamic_mlops.bootstrap import container as container_module
from dynamic_mlops.bootstrap.app_config import Config


@pytest.mark.e2e
def test_cli_help_exits_zero_without_creating_app_log(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit) as exc_info:
        container_module.main(["--help"])

    assert exc_info.value.code == 0
    assert "usage: dynamic-mlops" in capsys.readouterr().out
    assert not (tmp_path / "app.log").exists()


@pytest.mark.e2e
def test_cli_main_runs_full_pipeline_end_to_end(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    csv_path = tmp_path / "e2e.csv"
    pl.DataFrame({"PassengerId": [1, 2], "Sex": ["male", "female"]}).write_csv(csv_path)

    input_cfg_path = tmp_path / "tabular_classification_pipeline.yaml"
    default_cfg_path = tmp_path / "base.yaml"
    input_cfg_path.write_text(
        yaml.safe_dump(
            {
                "environment": "dev",
                "data": {
                    "name": "e2e",
                    "dataset_id": "e2e_ds",
                    "type": "csv",
                    "path": str(csv_path),
                    "include": "all",
                    "target_column": "Sex",
                },
                "data_validation": {
                    "missing_value_validation": {"missing_percentage": 25.0},
                    "data_type_validation": {
                        "columns": {
                            "col1": {"name": "PassengerId", "dtype": "int"},
                            "col2": {"name": "Sex", "dtype": "str"},
                        }
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    default_cfg_path.write_text(
        yaml.safe_dump(
            {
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
        ),
        encoding="utf-8",
    )

    def _isolated_config_factory() -> Config:
        return Config(
            ROOT_PATH=tmp_path,
            LOCAL_DATA_ROOT_PATH=tmp_path / "data",
            LOCAL_DATA_RAW_PATH=tmp_path / "data" / "raw",
            LOCAL_DATA_PROCESSED_PATH=tmp_path / "data" / "processed",
            LOCAL_ARTIFACTS_ROOT_PATH=tmp_path / "artifacts",
            DATASTORAGE_ARTIFACT_BASE_PATH=tmp_path / "datastorage_artifacts",
        )

    monkeypatch.setattr(container_module, "Config", _isolated_config_factory)

    container_module.main([str(input_cfg_path), str(default_cfg_path)])

    stdout = capsys.readouterr().out
    assert "Context result:" in stdout
    assert (tmp_path / "app.log").exists()
    assert (tmp_path / "artifacts" / "artifacts.json").exists()
