from dynamic_mlops.application.schemas.input_config_schema import MLConfig
from dynamic_mlops.application.tasks.data_ingestor import CsvIngestor
from dynamic_mlops.domain.dataset_core.base import TabularSourceReaderBase
from dynamic_mlops.domain.tasks.base import TaskBase


class DataIngestorFactory:
    """Factory for creating data ingestion tasks with injected reader ports."""

    def __init__(self, source_reader: TabularSourceReaderBase) -> None:
        self.source_reader = source_reader

    def create_task(self, task_name: str, input_source_config: MLConfig) -> TaskBase:
        """Create a configured data ingestion task for the requested task name."""
        if task_name == "csv_data_ingestor":
            return CsvIngestor(
                data_path=input_source_config.data.path,
                source_reader=self.source_reader,
            )
        raise ValueError(f"Unsupported ingestor type: {task_name}")
