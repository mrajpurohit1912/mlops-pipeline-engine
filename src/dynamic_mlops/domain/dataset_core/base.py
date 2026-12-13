from abc import ABC, abstractmethod
from pathlib import Path

from dynamic_mlops.domain.dataset_core.dto import (
    ColumnMissingStats,
    DatasetSaveRequest,
)


class DatasetManagerBase(ABC):
    """
    Base class for dataset management operations.
    """

    def __init__(self, base_path: Path):
        self.base_path = base_path

    @abstractmethod
    def save_dataset(
        self,
        dataset: object,
        request: DatasetSaveRequest,
    ) -> Path:
        """
        Saves a dataset to the specified path.
        """
        pass

    @abstractmethod
    def load_dataset(self, path: Path) -> object:
        """
        Loads a dataset from the specified path.
        """
        pass


class TabularSourceReaderBase(ABC):
    """Port for reading tabular source files into an in-memory dataset object."""

    @abstractmethod
    def read_source(self, source_path: Path, source_format: str = "csv") -> object:
        """Read a raw tabular source file from disk or external storage."""
        ...


class TabularProfilerBase(ABC):
    """Port for inspecting tabular dataset schema types and null statistics."""

    @abstractmethod
    def get_missing_stats(self, dataset: object) -> dict[str, ColumnMissingStats]:
        """Return missing and total row counts keyed by column name."""
        ...

    @abstractmethod
    def get_column_types(self, dataset: object) -> dict[str, str]:
        """Return normalized logical types ('int', 'float', 'str', 'bool', ...) per column."""
        ...
