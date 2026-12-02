import argparse
from pathlib import Path

from configs.app_config import Config
from domain.config_parser.factory import ConfigParserFactory
from application.configuration_engine import ConfigurationEngine
from application.dag.dag_generator import DAGGenerator
from domain.schema_validator.factory import SchemaValidatorFactory
from application.orchestrator.orchestrator import PipelineOrchestrator
from application.pipeline.tabular_classification_pipeline import TabularClassificationPipeline
from bootstrap.bootstrap import RuntimeBootstrapper
from infrastructure.artifacts_manager.artifact_manager import ArtifactManager
from application.factories.dataset_manager_factory import DatasetManagerFactory



def main():
    config = Config()
    RuntimeBootstrapper(config).bootstrap()

    parser = argparse.ArgumentParser()
    parser.add_argument("config_path", type=Path)
    parser.add_argument("default_config_path", type=Path)
    args = parser.parse_args()

    input_config_parser = ConfigParserFactory.get_parser(
        args.config_path.suffix.lstrip(".")
    )
    default_config_parser = ConfigParserFactory.get_parser(
        args.default_config_path.suffix.lstrip(".")
    )

    input_schema_validator = SchemaValidatorFactory.get_schema_validator(
        args.config_path
    )
    default_schema_validator = SchemaValidatorFactory.get_schema_validator(
        args.default_config_path
    )

    dag_generator = DAGGenerator()

    configuration_engine = ConfigurationEngine(
        input_config_parser,
        default_config_parser,
        input_schema_validator,
        default_schema_validator,
        dag_generator,
    )

    if "tabular_classification_pipeline" or "tabular_regression_pipeline" in str(args.config_path):
        dataset_manager = DatasetManagerFactory.get_dataset_manager("tabular",config.DATASTORAGE_ARTIFACT_BASE_PATH)

    artifact_manager = ArtifactManager()

    orchestrator = PipelineOrchestrator(artifact_manager,dataset_manager)
    tabular_classification_pipeline = TabularClassificationPipeline(
        configuration_engine, orchestrator
    )

    context_result = tabular_classification_pipeline.run(
        args.config_path, args.default_config_path
    )

    print(f"Context result: {context_result}")


if __name__ == "__main__":
    main()
