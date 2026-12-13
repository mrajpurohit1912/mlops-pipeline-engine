from pathlib import Path
from uuid import uuid4

from dynamic_mlops.application.configuration_engine import ConfigurationEngine
from dynamic_mlops.application.orchestrator.orchestrator import PipelineOrchestrator
from dynamic_mlops.domain.models.metadata import PipelineExecutionResult


class TabularClassificationPipeline:
    def __init__(
        self,
        configuration_engine: ConfigurationEngine,
        orchestrator: PipelineOrchestrator,
    ) -> None:
        self.configuration_engine = configuration_engine
        self.orchestrator = orchestrator

    def run(
        self,
        input_config_path: Path,
        default_config_path: Path,
    ) -> PipelineExecutionResult:
        """Build the execution plan from configs and run it through the orchestrator."""
        execution_plan = self.configuration_engine.build_execution_plan(
            input_config_path,
            default_config_path,
        )

        return self.orchestrator.run(
            stages=execution_plan.stages,
            pipeline_run_id=str(uuid4()),
            dataset_id=execution_plan.dataset_id,
        )
