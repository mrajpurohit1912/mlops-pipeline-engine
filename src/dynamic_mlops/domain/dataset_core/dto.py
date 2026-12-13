from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DatasetSaveRequest(BaseModel):
    dataset_layer: Literal["raw", "processed", "final"]
    dataset_name: str
    execution_date: date
    pipeline_run_id: str
    version: str = Field(default="1.0")

    format: Literal["parquet", "csv"] = Field(default="parquet")

    model_config = ConfigDict(frozen=True)


class ColumnMissingStats(BaseModel):
    """Missing-value counts for a single dataset column."""

    missing_count: int
    total_count: int

    model_config = ConfigDict(frozen=True)
