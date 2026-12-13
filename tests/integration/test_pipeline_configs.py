from pathlib import Path

import pytest

from dynamic_mlops.application.schemas.base_config_schema import DefaultConfig
from dynamic_mlops.application.schemas.input_config_schema import MLConfig
from dynamic_mlops.bootstrap.app_config import Config
from dynamic_mlops.bootstrap.container import ApplicationContainer
from dynamic_mlops.infrastructure.config_parser.factory import ConfigParserFactory


@pytest.mark.integration
def test_repository_pipeline_yaml_configs_validate_against_schemas() -> None:
    app_config = Config()
    pipelines_dir = app_config.ROOT_PATH / "configs" / "pipelines"
    yaml_parser = ConfigParserFactory.get_parser("yaml")

    raw_input = yaml_parser.parse(
        pipelines_dir / "tabular_classification_pipeline.yaml"
    )
    raw_default = yaml_parser.parse(pipelines_dir / "base.yaml")

    ml_config = MLConfig.model_validate(raw_input)
    default_config = DefaultConfig.model_validate(raw_default)

    assert ml_config.data.dataset_id == "dataset_id_titanic"
    assert len(default_config.stages) >= 2


@pytest.mark.integration
def test_application_container_rejects_unsupported_pipeline_config(
    tmp_path: Path,
) -> None:
    container = ApplicationContainer(Config())

    with pytest.raises(ValueError, match="Unsupported pipeline config path"):
        container.build_pipeline(
            tmp_path / "unknown_pipeline.yaml",
            tmp_path / "base.yaml",
        )
