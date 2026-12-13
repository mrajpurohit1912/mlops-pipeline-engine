from pathlib import Path

from dynamic_mlops.application.dag.dag_generator import DAGGenerator
from dynamic_mlops.application.schemas.base_config_schema import DefaultConfig
from dynamic_mlops.application.schemas.input_config_schema import MLConfig
from dynamic_mlops.domain.config_parser.base import ParserBase
from dynamic_mlops.domain.models.execution_plan import PipelineExecutionPlan


class ConfigurationEngine:
    def __init__(
        self,
        input_config_parser: ParserBase,
        default_config_parser: ParserBase,
        dag_generator: DAGGenerator,
    ) -> None:
        self.input_config_parser = input_config_parser
        self.default_config_parser = default_config_parser
        self.dag_generator = dag_generator

    def build_execution_plan(
        self, input_config_path: Path, default_config_path: Path
    ) -> PipelineExecutionPlan:
        """Parse, validate, and compile pipeline configs into an execution plan."""
        raw_input_config = self.input_config_parser.parse(input_config_path)
        raw_default_config = self.default_config_parser.parse(default_config_path)
        validated_input_config = MLConfig.model_validate(raw_input_config)
        validated_default_config = DefaultConfig.model_validate(raw_default_config)
        stages = self.dag_generator.generate_execution_plan(
            validated_input_config, validated_default_config
        )
        return PipelineExecutionPlan(
            stages=stages,
            dataset_id=validated_input_config.data.dataset_id,
        )
