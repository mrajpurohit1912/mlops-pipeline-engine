from pathlib import Path

import pytest

from dynamic_mlops.application.dag.dag_generator import DAGGenerator
from dynamic_mlops.application.factories.data_ingestor_factory import (
    DataIngestorFactory,
)
from dynamic_mlops.application.factories.data_validator_factory import (
    DataValidatorFactory,
)
from dynamic_mlops.application.schemas.base_config_schema import (
    DefaultConfig,
    Stage,
    Task,
    TaskNames,
)
from dynamic_mlops.application.schemas.input_config_schema import MLConfig
from tests.fakes import (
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
def test_dag_generator_creates_stages_and_tasks_for_enabled_entries(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
    sample_default_config_dict: dict[str, object],
) -> None:
    ml_config = MLConfig.model_validate(sample_input_config_dict)
    default_config = DefaultConfig.model_validate(sample_default_config_dict)

    stages = _make_dag_generator(tmp_path).generate_execution_plan(
        ml_config, default_config
    )

    assert [stage.name for stage in stages] == [
        "data_ingestion_stage",
        "data_validation_stage",
    ]
    assert [task.name for task in stages[0].tasks] == ["csv_data_ingestor"]
    assert [task.name for task in stages[1].tasks] == [
        "missing_value_validator",
        "data_type_validator",
    ]


@pytest.mark.unit
def test_dag_generator_skips_disabled_stage_and_disabled_task(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
) -> None:
    ml_config = MLConfig.model_validate(sample_input_config_dict)
    default_config = DefaultConfig(
        stages=[
            Stage(
                enabled=False,
                stage_name="data_ingestion",
                tasks=[Task(enabled=True, task_name=TaskNames.csv_data_ingestor)],
            ),
            Stage(
                enabled=True,
                stage_name="data_validation",
                tasks=[
                    Task(enabled=False, task_name=TaskNames.missing_value_validator),
                    Task(enabled=True, task_name=TaskNames.data_type_validator),
                ],
            ),
        ]
    )

    stages = _make_dag_generator(tmp_path).generate_execution_plan(
        ml_config, default_config
    )

    assert [stage.name for stage in stages] == ["data_validation_stage"]
    assert [task.name for task in stages[0].tasks] == ["data_type_validator"]


@pytest.mark.unit
def test_factories_reject_unsupported_task_names(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
) -> None:
    ml_config = MLConfig.model_validate(sample_input_config_dict)
    ingestor_factory = DataIngestorFactory(FakeTabularSourceReader())
    validator_factory = DataValidatorFactory(
        FakeTabularProfiler(), FakeReportWriter(tmp_path)
    )

    with pytest.raises(ValueError, match="Unsupported ingestor type"):
        ingestor_factory.create_task("parquet_ingestor", ml_config)

    with pytest.raises(ValueError, match="Unsupported validator type"):
        validator_factory.create_task("drift_validator", ml_config)
