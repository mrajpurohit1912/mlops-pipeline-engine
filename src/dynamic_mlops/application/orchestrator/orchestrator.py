import logging

from dynamic_mlops.domain.artifacts_core.base import ArtifactManagerBase
from dynamic_mlops.domain.dataset_core.base import DatasetManagerBase
from dynamic_mlops.domain.models.metadata import (
    PipelineContext,
    PipelineExecutionResult,
)
from dynamic_mlops.domain.stages.base import StageBase

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """
    Orchestrates the execution of a pipeline by running a list of stages.
    """

    def __init__(
        self,
        artifact_manager: ArtifactManagerBase,
        dataset_manager: DatasetManagerBase,
    ) -> None:
        self.artifact_manager = artifact_manager
        self.dataset_manager = dataset_manager

    def run(
        self,
        stages: list[StageBase],
        pipeline_run_id: str,
        dataset_id: str,
    ) -> PipelineExecutionResult:
        """
        Executes a pipeline by running its stages in sequence.

        Args:
            stages: A list of `StageBase` objects representing the pipeline's
                    execution plan.
            pipeline_run_id: Unique identifier for this pipeline execution.
            dataset_id: Identifier of the dataset being processed in this run.

        Returns:
            The pipeline execution result after all stages have been executed.
        """
        logger.info("Starting pipeline execution.")
        stage_results = {}

        context = PipelineContext(
            pipeline_run_id=pipeline_run_id,
            dataset_id=dataset_id,
            artifact_manager=self.artifact_manager,
            dataset_manager=self.dataset_manager,
        )

        for stage in stages:
            result = stage.run(context)
            stage_results[stage.name] = result

        return PipelineExecutionResult(
            pipeline_run_id=pipeline_run_id,
            stages=stage_results,
        )

    # def stage_manager(self,result):#result has to be the metadata + result of task/stage
    #     """
    #     Checks the status of the stage/task and update in Metadata Store.

    #     Args:
    #         result: The result of the stage/task
    #     Return:
    #         None
    #     """

    #     if result.status == "SUCCESS":# Complete the logic here
    #         pass
    #     else:
    #         pass
