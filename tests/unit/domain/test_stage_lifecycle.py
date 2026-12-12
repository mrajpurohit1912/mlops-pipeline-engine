from datetime import date

import pytest
from pydantic import ValidationError

from dynamic_mlops.domain.dataset_core.dto import DatasetSaveRequest
from dynamic_mlops.domain.models.metadata import ExecutionStatus, PipelineContext
from dynamic_mlops.domain.stages.stages import DataIngestionStage, DataValidationStage
from dynamic_mlops.domain.tasks.base import TaskBase
from tests.fakes import DummyTask


@pytest.mark.unit
def test_stage_instances_do_not_share_tasks_list() -> None:
    stage_one = DataIngestionStage()
    stage_two = DataIngestionStage()

    stage_one.add_task(DummyTask("task_a"))

    assert len(stage_one.tasks) == 1
    assert len(stage_two.tasks) == 0


@pytest.mark.unit
def test_stage_constructor_copies_passed_tasks_sequence() -> None:
    initial_tasks: list[TaskBase] = [DummyTask("task_1")]
    stage = DataValidationStage(tasks=initial_tasks)

    initial_tasks.append(DummyTask("task_2"))

    assert [task.name for task in stage.tasks] == ["task_1"]
    assert stage.depends_on == ("data_ingestion_stage",)


@pytest.mark.unit
def test_stage_run_executes_tasks_in_order_and_updates_context(
    pipeline_context: PipelineContext,
) -> None:
    task_1 = DummyTask("first_task")
    task_2 = DummyTask("second_task", artifacts={"report": "rep-1"})
    stage = DataIngestionStage(tasks=[task_1, task_2])

    result = stage.run(pipeline_context)

    assert result.metadata.status == ExecutionStatus.COMPLETED
    assert result.metadata.started_at is not None
    assert result.metadata.end_at is not None
    assert list(result.task_results.keys()) == ["first_task", "second_task"]
    assert set(pipeline_context.task_results.keys()) == {"first_task", "second_task"}
    assert task_1.executed_with == ["run-123"]
    assert task_2.executed_with == ["run-123"]


@pytest.mark.unit
def test_stage_run_propagates_task_failure(
    pipeline_context: PipelineContext,
) -> None:
    failing_task = DummyTask("broken_task", should_fail=True)
    downstream_task = DummyTask("never_runs")
    stage = DataIngestionStage(tasks=[failing_task, downstream_task])

    with pytest.raises(RuntimeError, match="boom"):
        stage.run(pipeline_context)

    assert downstream_task.executed_with == []


@pytest.mark.unit
def test_dataset_save_request_is_frozen() -> None:
    request = DatasetSaveRequest(
        dataset_layer="raw",
        dataset_name="titanic",
        execution_date=date(2026, 12, 5),
        pipeline_run_id="run-1",
    )

    with pytest.raises(ValidationError):
        request.version = "2.0"
