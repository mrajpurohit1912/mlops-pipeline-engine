from pathlib import Path

import pytest

from dynamic_mlops.application.configuration_engine import ConfigurationEngine
from dynamic_mlops.application.dag.dag_generator import DAGGenerator
from dynamic_mlops.application.factories.data_ingestor_factory import (
    DataIngestorFactory,
)
from dynamic_mlops.application.factories.data_validator_factory import (
    DataValidatorFactory,
)
from dynamic_mlops.application.orchestrator.orchestrator import PipelineOrchestrator
from dynamic_mlops.application.pipeline.tabular_classification_pipeline import (
    TabularClassificationPipeline,
)
from dynamic_mlops.domain.dataset_core.dto import ColumnMissingStats
from dynamic_mlops.domain.models.metadata import ExecutionStatus
from dynamic_mlops.domain.stages.stages import DataIngestionStage, DataValidationStage
from tests.fakes import (
    DummyTask,
    FakeArtifactManager,
    FakeDatasetManager,
    FakeParser,
    FakeReportWriter,
    FakeTabularProfiler,
    FakeTabularSourceReader,
)


@pytest.mark.unit
def test_orchestrator_runs_stages_and_collects_results(
    fake_artifact_manager: FakeArtifactManager,
    fake_dataset_manager: FakeDatasetManager,
) -> None:
    stage_1 = DataIngestionStage(tasks=[DummyTask("ingest")])
    stage_2 = DataValidationStage(tasks=[DummyTask("validate")])
    orchestrator = PipelineOrchestrator(fake_artifact_manager, fake_dataset_manager)

    result = orchestrator.run(
        stages=[stage_1, stage_2],
        pipeline_run_id="run-xyz",
        dataset_id="ds-xyz",
    )

    assert result.pipeline_run_id == "run-xyz"
    assert list(result.stages.keys()) == [
        "data_ingestion_stage",
        "data_validation_stage",
    ]
    assert (
        result.stages["data_ingestion_stage"].metadata.status
        == ExecutionStatus.COMPLETED
    )
    assert (
        result.stages["data_validation_stage"].metadata.status
        == ExecutionStatus.COMPLETED
    )


@pytest.mark.unit
def test_tabular_classification_pipeline_executes_end_to_end_with_fakes(
    tmp_path: Path,
    sample_input_config_dict: dict[str, object],
    sample_default_config_dict: dict[str, object],
    fake_artifact_manager: FakeArtifactManager,
    fake_dataset_manager: FakeDatasetManager,
) -> None:
    input_path = tmp_path / "input.yaml"
    default_path = tmp_path / "base.yaml"
    parser = FakeParser(
        {
            input_path: sample_input_config_dict,
            default_path: sample_default_config_dict,
        }
    )
    profiler = FakeTabularProfiler(
        missing_stats={
            "PassengerId": ColumnMissingStats(missing_count=0, total_count=5),
            "Age": ColumnMissingStats(missing_count=1, total_count=5),
            "Sex": ColumnMissingStats(missing_count=0, total_count=5),
        },
        column_types={"PassengerId": "int", "Age": "float", "Sex": "str"},
    )
    dag_generator = DAGGenerator(
        ingestor_factory=DataIngestorFactory(FakeTabularSourceReader([{"row": 1}])),
        validator_factory=DataValidatorFactory(
            tabular_profiler=profiler,
            report_writer=FakeReportWriter(tmp_path),
        ),
    )
    config_engine = ConfigurationEngine(parser, parser, dag_generator)
    orchestrator = PipelineOrchestrator(fake_artifact_manager, fake_dataset_manager)
    pipeline = TabularClassificationPipeline(config_engine, orchestrator)

    result = pipeline.run(input_path, default_path)

    assert list(result.stages.keys()) == [
        "data_ingestion_stage",
        "data_validation_stage",
    ]
    assert (
        result.stages["data_validation_stage"]
        .task_results["data_type_validator"]
        .metadata.status
        == ExecutionStatus.COMPLETED
    )
