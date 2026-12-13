from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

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
from dynamic_mlops.bootstrap.app_config import Config
from dynamic_mlops.bootstrap.bootstrap import RuntimeBootstrapper
from dynamic_mlops.infrastructure.artifacts_manager.artifact_manager import (
    ArtifactManager,
)
from dynamic_mlops.infrastructure.artifacts_manager.report_writer import (
    LocalJsonReportWriter,
)
from dynamic_mlops.infrastructure.config_parser.factory import ConfigParserFactory
from dynamic_mlops.infrastructure.dataset_manager.dataset_manager_factory import (
    DatasetManagerFactory,
)
from dynamic_mlops.infrastructure.dataset_manager.polars_tabular_adapter import (
    PolarsSourceReader,
    PolarsTabularProfiler,
)
from dynamic_mlops.presentation.cli import parse_args, render_result


@dataclass(frozen=True)
class ApplicationContainer:
    """Composition root wiring infrastructure adapters into application pipelines."""

    config: Config

    def build_pipeline(
        self, config_path: Path, default_config_path: Path
    ) -> TabularClassificationPipeline:
        input_config_parser = ConfigParserFactory.get_parser(
            config_path.suffix.lstrip(".")
        )
        default_config_parser = ConfigParserFactory.get_parser(
            default_config_path.suffix.lstrip(".")
        )

        ingestor_factory = DataIngestorFactory(
            source_reader=PolarsSourceReader(),
        )
        validator_factory = DataValidatorFactory(
            tabular_profiler=PolarsTabularProfiler(),
            report_writer=LocalJsonReportWriter(
                base_dir=self.config.LOCAL_ARTIFACTS_ROOT_PATH
            ),
        )
        dag_generator = DAGGenerator(
            ingestor_factory=ingestor_factory,
            validator_factory=validator_factory,
        )

        configuration_engine = ConfigurationEngine(
            input_config_parser=input_config_parser,
            default_config_parser=default_config_parser,
            dag_generator=dag_generator,
        )

        config_path_str = str(config_path)
        if (
            "tabular_classification_pipeline" in config_path_str
            or "tabular_regression_pipeline" in config_path_str
        ):
            dataset_manager = DatasetManagerFactory.get_dataset_manager(
                "tabular", self.config.DATASTORAGE_ARTIFACT_BASE_PATH
            )
        else:
            raise ValueError(f"Unsupported pipeline config path: {config_path}")

        artifact_manager = ArtifactManager(
            store_type="local",
            tracking_uri=str(self.config.LOCAL_ARTIFACTS_ROOT_PATH),
        )
        orchestrator = PipelineOrchestrator(artifact_manager, dataset_manager)
        return TabularClassificationPipeline(configuration_engine, orchestrator)


def main(argv: Sequence[str] | None = None) -> None:
    """Application entrypoint: parse CLI args, bootstrap runtime, and execute pipeline."""
    cli_args = parse_args(argv)

    config = Config()
    RuntimeBootstrapper(config).bootstrap()

    pipeline = ApplicationContainer(config).build_pipeline(
        cli_args.config_path,
        cli_args.default_config_path,
    )
    result = pipeline.run(cli_args.config_path, cli_args.default_config_path)
    render_result(result)


if __name__ == "__main__":
    main()
