from pathlib import Path

import pytest
from pydantic import ValidationError

from dynamic_mlops.application.configuration_engine import ConfigurationEngine
from dynamic_mlops.application.dag.dag_generator import DAGGenerator
from dynamic_mlops.application.factories.data_ingestor_factory import (
    DataIngestorFactory,
)
from dynamic_mlops.application.factories.data_validator_factory import (
    DataValidatorFactory,
)
from tests.fakes import (
    FakeParser,
    FakeReportWriter,
    FakeTabularProfiler,
    FakeTabularSourceReader,
)


def _make_dag_generator(tmp_path: Path) -> DAGGenerator:
    return DAGGenerator(
        ingestor_factory=DataIngestorFactory(FakeTabularSourceReader()),
        validator_factory=DataValidatorFactory(
            tabular_profiler=FakeTabularProfiler(),
            report_writer=FakeReportWriter(tmp_path),
        ),
    )


@pytest.mark.unit
def test_configuration_engine_builds_execution_plan(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
    sample_default_config_dict: dict[str, object],
) -> None:
    input_path = tmp_path / "input.yaml"
    default_path = tmp_path / "base.yaml"
    parser = FakeParser(
        {
            input_path: sample_input_config_dict,
            default_path: sample_default_config_dict,
        }
    )
    engine = ConfigurationEngine(parser, parser, _make_dag_generator(tmp_path))

    plan = engine.build_execution_plan(input_path, default_path)

    assert plan.dataset_id == "dataset_id_titanic"
    assert [stage.name for stage in plan.stages] == [
        "data_ingestion_stage",
        "data_validation_stage",
    ]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("missing_percentage", "environment"),
    [
        (150.0, "dev"),
        (-5.0, "dev"),
        (10.0, "invalid_env"),
    ],
)
def test_configuration_engine_rejects_invalid_input_schema(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
    sample_default_config_dict: dict[str, object],
    missing_percentage: float,
    environment: str,
) -> None:
    bad_input: dict[str, object] = {
        "environment": environment,
        "data": sample_input_config_dict["data"],
        "data_validation": {
            "missing_value_validation": {"missing_percentage": missing_percentage},
            "data_type_validation": {"columns": {}},
        },
    }

    input_path = tmp_path / "input.yaml"
    default_path = tmp_path / "base.yaml"
    parser = FakeParser(
        {input_path: bad_input, default_path: sample_default_config_dict}
    )
    engine = ConfigurationEngine(parser, parser, _make_dag_generator(tmp_path))

    with pytest.raises(ValidationError):
        engine.build_execution_plan(input_path, default_path)


@pytest.mark.unit
def test_configuration_engine_rejects_invalid_default_schema(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
) -> None:
    input_path = tmp_path / "input.yaml"
    default_path = tmp_path / "base.yaml"
    bad_default: dict[str, object] = {
        "stages": [
            {
                "enabled": True,
                "stage_name": "unknown_stage",
                "tasks": [],
            }
        ]
    }
    parser = FakeParser(
        {input_path: sample_input_config_dict, default_path: bad_default}
    )
    engine = ConfigurationEngine(parser, parser, _make_dag_generator(tmp_path))

    with pytest.raises(ValidationError):
        engine.build_execution_plan(input_path, default_path)
