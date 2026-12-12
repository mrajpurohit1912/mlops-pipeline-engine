import json
from pathlib import Path

import polars as pl
import pytest

from dynamic_mlops.infrastructure.artifacts_manager.report_writer import (
    LocalJsonReportWriter,
)
from dynamic_mlops.infrastructure.dataset_manager.polars_tabular_adapter import (
    PolarsSourceReader,
    PolarsTabularProfiler,
)


@pytest.mark.contract
def test_polars_source_reader_reads_csv_and_parquet(tmp_path: Path) -> None:
    df = pl.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    csv_path = tmp_path / "sample.csv"
    parquet_path = tmp_path / "sample.parquet"
    df.write_csv(csv_path)
    df.write_parquet(parquet_path)

    reader = PolarsSourceReader()

    assert reader.read_source(csv_path, "csv").equals(df)
    assert reader.read_source(parquet_path, "parquet").equals(df)
    with pytest.raises(ValueError, match="Unsupported tabular source format"):
        reader.read_source(csv_path, "xlsx")


@pytest.mark.contract
def test_polars_tabular_profiler_inspects_missing_stats_and_types() -> None:
    df = pl.DataFrame(
        {
            "id": [1, 2, 3],
            "score": [1.5, None, 3.0],
            "label": ["a", "b", None],
            "active": [True, False, True],
        }
    )
    profiler = PolarsTabularProfiler()

    missing_stats = profiler.get_missing_stats(df)
    col_types = profiler.get_column_types(df)

    assert missing_stats["id"].missing_count == 0
    assert missing_stats["score"].missing_count == 1
    assert missing_stats["score"].total_count == 3
    assert col_types == {
        "id": "int",
        "score": "float",
        "label": "str",
        "active": "bool",
    }

    with pytest.raises(TypeError, match="Expected Polars DataFrame"):
        profiler.get_missing_stats({"not": "df"})


@pytest.mark.contract
def test_local_json_report_writer_writes_valid_json(tmp_path: Path) -> None:
    writer = LocalJsonReportWriter(base_dir=tmp_path / "reports")
    payload: dict[str, object] = {"validation_type": "missing", "passed": True}

    report_path = writer.write_json_report("sample_report", payload)

    assert report_path.exists()
    assert json.loads(report_path.read_text(encoding="utf-8")) == payload
