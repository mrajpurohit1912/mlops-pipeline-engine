from pathlib import Path
from typing import override

import polars as pl

from dynamic_mlops.domain.dataset_core.base import (
    TabularProfilerBase,
    TabularSourceReaderBase,
)
from dynamic_mlops.domain.dataset_core.dto import ColumnMissingStats


class PolarsSourceReader(TabularSourceReaderBase):
    """Polars-backed implementation for reading tabular source files."""

    @override
    def read_source(
        self, source_path: Path, source_format: str = "csv"
    ) -> pl.DataFrame:
        fmt = source_format.lower()
        if fmt == "csv":
            return pl.read_csv(source_path)
        if fmt == "parquet":
            return pl.read_parquet(source_path)
        raise ValueError(f"Unsupported tabular source format: {source_format}")


class PolarsTabularProfiler(TabularProfilerBase):
    """Polars-backed implementation for missing-value and dtype inspection."""

    _DTYPE_GROUPS: tuple[tuple[tuple[type[pl.DataType], ...], str], ...] = (
        (
            (
                pl.Int64,
                pl.Int32,
                pl.Int16,
                pl.Int8,
                pl.UInt64,
                pl.UInt32,
                pl.UInt16,
                pl.UInt8,
            ),
            "int",
        ),
        ((pl.Float64, pl.Float32), "float"),
        ((pl.Utf8, pl.String), "str"),
        ((pl.Boolean,), "bool"),
    )

    @staticmethod
    def _ensure_dataframe(dataset: object) -> pl.DataFrame:
        if not isinstance(dataset, pl.DataFrame):
            raise TypeError(f"Expected Polars DataFrame, got {type(dataset).__name__}.")
        return dataset

    @override
    def get_missing_stats(self, dataset: object) -> dict[str, ColumnMissingStats]:
        df = self._ensure_dataframe(dataset)
        total_count = len(df)
        return {
            col: ColumnMissingStats(
                missing_count=int(df[col].is_null().sum()),
                total_count=total_count,
            )
            for col in df.columns
        }

    @override
    def get_column_types(self, dataset: object) -> dict[str, str]:
        df = self._ensure_dataframe(dataset)
        result: dict[str, str] = {}
        for col in df.columns:
            dtype = df[col].dtype
            logical_type = str(dtype)
            for polars_types, normalized in self._DTYPE_GROUPS:
                if isinstance(dtype, polars_types):
                    logical_type = normalized
                    break
            result[col] = logical_type
        return result
