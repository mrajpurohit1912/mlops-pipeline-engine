from datetime import date
from pathlib import Path
from typing import Literal

import polars as pl
import pytest

from dynamic_mlops.domain.dataset_core.base import DatasetManagerBase
from dynamic_mlops.domain.dataset_core.dto import DatasetSaveRequest
from dynamic_mlops.infrastructure.dataset_manager.dataset_manager import (
    DatasetManagerImage,
    DatasetManagerTabular,
)
from dynamic_mlops.infrastructure.dataset_manager.dataset_manager_factory import (
    DatasetManagerFactory,
)


@pytest.mark.contract
def test_dataset_manager_factory_resolves_modalities(tmp_path: Path) -> None:
    tabular = DatasetManagerFactory.get_dataset_manager("tabular", tmp_path)
    image = DatasetManagerFactory.get_dataset_manager("image", tmp_path)

    assert isinstance(tabular, DatasetManagerBase)
    assert isinstance(tabular, DatasetManagerTabular)
    assert isinstance(image, DatasetManagerImage)

    with pytest.raises(ValueError, match="Unsupported dataset type"):
        DatasetManagerFactory.get_dataset_manager("audio", tmp_path)


@pytest.mark.contract
@pytest.mark.parametrize("fmt", ["parquet", "csv"])
def test_tabular_dataset_manager_round_trips_parquet_and_csv(
    tmp_path: Path, fmt: Literal["parquet", "csv"]
) -> None:
    manager = DatasetManagerTabular(tmp_path)
    df = pl.DataFrame({"PassengerId": [1, 2], "Survived": [0, 1]})
    request = DatasetSaveRequest(
        dataset_layer="raw",
        dataset_name="titanic",
        execution_date=date(2026, 12, 5),
        pipeline_run_id="run-1",
        version="1.0",
        format=fmt,
    )

    saved_path = manager.save_dataset(df, request)
    loaded = manager.load_dataset(saved_path)

    assert saved_path.exists()
    assert saved_path.suffix == f".{fmt}"
    assert loaded.equals(df)


@pytest.mark.contract
def test_tabular_dataset_manager_rejects_non_dataframe(tmp_path: Path) -> None:
    manager = DatasetManagerTabular(tmp_path)
    request = DatasetSaveRequest(
        dataset_layer="raw",
        dataset_name="titanic",
        execution_date=date(2026, 12, 5),
        pipeline_run_id="run-1",
    )

    with pytest.raises(TypeError, match="Expected Polars DataFrame"):
        manager.save_dataset({"not": "a_df"}, request)


@pytest.mark.contract
def test_image_dataset_manager_raises_not_implemented(tmp_path: Path) -> None:
    manager = DatasetManagerImage(tmp_path)
    request = DatasetSaveRequest(
        dataset_layer="raw",
        dataset_name="images",
        execution_date=date(2026, 12, 5),
        pipeline_run_id="run-1",
    )

    with pytest.raises(NotImplementedError):
        manager.save_dataset(b"bytes", request)

    with pytest.raises(NotImplementedError):
        manager.load_dataset(tmp_path / "img.png")
