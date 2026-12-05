from dynamic_mlops.application.schemas.input_config_schema import MLConfig
from dynamic_mlops.application.tasks.data_validators import (
    DataTypeValidator,
    MissingValueValidator,
)
from dynamic_mlops.domain.artifacts_core.base import ReportWriterBase
from dynamic_mlops.domain.dataset_core.base import TabularProfilerBase
from dynamic_mlops.domain.tasks.base import TaskBase


class DataValidatorFactory:
    """Factory for creating data validation tasks with injected profiler/report ports."""

    def __init__(
        self,
        tabular_profiler: TabularProfilerBase,
        report_writer: ReportWriterBase,
    ) -> None:
        self.tabular_profiler = tabular_profiler
        self.report_writer = report_writer

    def create_task(self, task_name: str, validation_config: MLConfig) -> TaskBase:
        """Create a configured data validation task for the requested task name."""
        if task_name == "missing_value_validator":
            return MissingValueValidator(
                missing_percentage=validation_config.data_validation.missing_value_validation.missing_percentage,
                profiler=self.tabular_profiler,
                report_writer=self.report_writer,
            )
        if task_name == "data_type_validator":
            column_dtype_config = {
                col.name: col.dtype
                for col in validation_config.data_validation.data_type_validation.columns.values()
            }
            return DataTypeValidator(
                column_config=column_dtype_config,
                profiler=self.tabular_profiler,
                report_writer=self.report_writer,
            )
        raise ValueError(f"Unsupported validator type: {task_name}")
