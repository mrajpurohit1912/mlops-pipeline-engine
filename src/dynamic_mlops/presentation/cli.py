import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from dynamic_mlops.domain.models.metadata import PipelineExecutionResult


@dataclass(frozen=True)
class CLIArgs:
    """Parsed command-line arguments for running a pipeline."""

    config_path: Path
    default_config_path: Path


def parse_args(argv: Sequence[str] | None = None) -> CLIArgs:
    """Parse CLI arguments without side effects or infrastructure dependencies."""
    parser = argparse.ArgumentParser(
        prog="dynamic-mlops",
        description="Run a config-driven Dynamic MLOps pipeline.",
    )
    parser.add_argument(
        "config_path",
        type=Path,
        nargs="?",
        default=Path("configs/pipelines/tabular_classification_pipeline.yaml"),
        help="Path to the pipeline input configuration file.",
    )
    parser.add_argument(
        "default_config_path",
        type=Path,
        nargs="?",
        default=Path("configs/pipelines/base.yaml"),
        help="Path to the default stage/task configuration file.",
    )
    namespace = parser.parse_args(argv)
    config_path: Path = namespace.config_path
    default_config_path: Path = namespace.default_config_path
    return CLIArgs(
        config_path=config_path,
        default_config_path=default_config_path,
    )


def render_result(result: PipelineExecutionResult) -> None:
    """Render the final pipeline execution result to standard output."""
    print(f"Context result: {result}")
