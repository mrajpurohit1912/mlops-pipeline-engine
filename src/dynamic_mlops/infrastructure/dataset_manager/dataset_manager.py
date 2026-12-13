from pathlib import Path
from typing import override

import polars as pl

from dynamic_mlops.domain.dataset_core.base import DatasetManagerBase
from dynamic_mlops.domain.dataset_core.dto import DatasetSaveRequest


class DatasetManagerTabular(DatasetManagerBase):
    """
    Implementation of DatasetManager for handling tabular dataset I/O operations.
    """

    @override
    def save_dataset(self, dataset: object, request: DatasetSaveRequest) -> Path:
        """
        Saves a Polars DataFrame to the configured path in parquet or csv format.
        """
        if not isinstance(dataset, pl.DataFrame):
            raise TypeError(f"Expected Polars DataFrame, got {type(dataset).__name__}.")

        dataset_path = (
            self.base_path
            / request.dataset_layer
            / request.execution_date.isoformat()
            / request.dataset_name
            / request.pipeline_run_id
            / request.version
        )

        dataset_path.mkdir(parents=True, exist_ok=True)
        file_path = dataset_path / f"{request.dataset_name}.{request.format}"

        if request.format == "csv":
            dataset.write_csv(file_path)
        else:
            dataset.write_parquet(file_path)

        return file_path

    @override
    def load_dataset(self, path: Path) -> pl.DataFrame:
        """
        Loads a tabular dataset from the specified path.
        """
        if path.suffix == ".csv":
            return pl.read_csv(path)
        return pl.read_parquet(path)


class DatasetManagerImage(DatasetManagerBase):
    """
    Implementation of DatasetManager for handling image dataset I/O operations.
    """

    @override
    def save_dataset(self, dataset: object, request: DatasetSaveRequest) -> Path:
        """
        Saves an image dataset to the specified path.
        """
        raise NotImplementedError("Image dataset saving is not implemented yet.")

    @override
    def load_dataset(self, path: Path) -> object:
        """
        Loads an image dataset from the specified path.
        """
        raise NotImplementedError("Image dataset loading is not implemented yet.")
