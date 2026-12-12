from pathlib import Path

import pytest

from dynamic_mlops.domain.models.metadata import PipelineExecutionResult
from dynamic_mlops.presentation.cli import parse_args, render_result


@pytest.mark.unit
def test_parse_args_uses_default_config_paths() -> None:
    args = parse_args([])

    assert args.config_path == Path(
        "configs/pipelines/tabular_classification_pipeline.yaml"
    )
    assert args.default_config_path == Path("configs/pipelines/base.yaml")


@pytest.mark.unit
def test_parse_args_accepts_custom_positional_paths() -> None:
    args = parse_args(["custom/input.yaml", "custom/base.yaml"])

    assert args.config_path == Path("custom/input.yaml")
    assert args.default_config_path == Path("custom/base.yaml")


@pytest.mark.unit
def test_render_result_prints_execution_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    result = PipelineExecutionResult(pipeline_run_id="run-1", stages={})

    render_result(result)

    captured = capsys.readouterr()
    assert "Context result:" in captured.out
    assert "run-1" in captured.out
