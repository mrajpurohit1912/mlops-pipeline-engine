from dynamic_mlops.application.factories.data_ingestor_factory import (
    DataIngestorFactory,
)
from dynamic_mlops.application.factories.data_validator_factory import (
    DataValidatorFactory,
)
from dynamic_mlops.application.schemas.base_config_schema import DefaultConfig
from dynamic_mlops.application.schemas.input_config_schema import MLConfig
from dynamic_mlops.domain.stages.base import StageBase
from dynamic_mlops.domain.stages.stages import DataIngestionStage, DataValidationStage


class DAGGenerator:
    """Generates the pipeline's execution plan as a list of stages (the DAG)."""

    def __init__(
        self,
        ingestor_factory: DataIngestorFactory,
        validator_factory: DataValidatorFactory,
    ) -> None:
        self.ingestor_factory = ingestor_factory
        self.validator_factory = validator_factory

    def generate_execution_plan(
        self, validated_input_config: MLConfig, validated_default_config: DefaultConfig
    ) -> list[StageBase]:
        """Generate an ordered list of stages based on the pipeline configuration."""
        stages: list[StageBase] = []

        for stage_config in validated_default_config.stages:
            if stage_config.enabled and stage_config.stage_name == "data_ingestion":
                ingestion_stage = DataIngestionStage()
                for task in stage_config.tasks:
                    if task.enabled:
                        ingestion_task = self.ingestor_factory.create_task(
                            task.task_name, validated_input_config
                        )
                        ingestion_stage.add_task(ingestion_task)
                stages.append(ingestion_stage)

            elif stage_config.enabled and stage_config.stage_name == "data_validation":
                data_validation_stage = DataValidationStage()
                for task in stage_config.tasks:
                    if task.enabled:
                        validation_task = self.validator_factory.create_task(
                            task.task_name, validated_input_config
                        )
                        data_validation_stage.add_task(validation_task)
                stages.append(data_validation_stage)

        return stages
