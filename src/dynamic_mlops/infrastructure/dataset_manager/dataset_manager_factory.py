from pathlib import Path

from dynamic_mlops.domain.dataset_core.base import DatasetManagerBase
from dynamic_mlops.infrastructure.dataset_manager.dataset_manager import (
    DatasetManagerImage,
    DatasetManagerTabular,
)


class DatasetManagerFactory:
    """Factory for creating dataset manager instances by modality."""

    @staticmethod
    def get_dataset_manager(dataset_type: str, base_path: Path) -> DatasetManagerBase:
        if dataset_type == "tabular":
            return DatasetManagerTabular(base_path)
        if dataset_type == "image":
            return DatasetManagerImage(base_path)
        raise ValueError(f"Unsupported dataset type: {dataset_type}")
