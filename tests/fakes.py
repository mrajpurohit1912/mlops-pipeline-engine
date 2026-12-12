from datetime import UTC, datetime
from pathlib import Path
from typing import override
from uuid import uuid4

from dynamic_mlops.domain.artifacts_core.base import (
    ArtifactManagerBase,
    ReportWriterBase,
)
from dynamic_mlops.domain.artifacts_core.models import ArtifactsInput, ArtifactsOutput
from dynamic_mlops.domain.config_parser.base import ParserBase
from dynamic_mlops.domain.dataset_core.base import (
    DatasetManagerBase,
    TabularProfilerBase,
    TabularSourceReaderBase,
)
from dynamic_mlops.domain.dataset_core.dto import (
    ColumnMissingStats,
    DatasetSaveRequest,
)
from dynamic_mlops.domain.models.metadata import (
    ExecutionStatus,
    PipelineContext,
    TaskExecutionResult,
)
from dynamic_mlops.domain.tasks.base import TaskBase


class FakeParser(ParserBase):
    """In-memory config parser mapping Paths to raw config dictionaries."""

    def __init__(self, configs: dict[Path, dict[str, object]]) -> None:
        self._configs = configs

    @override
    def parse(self, config_path: Path) -> dict[str, object]:
        if config_path not in self._configs:
            raise FileNotFoundError(f"Config not found: {config_path}")
        return self._configs[config_path]


class FakeArtifactManager(ArtifactManagerBase):
    """In-memory artifact store implementing ArtifactManagerBase."""

    def __init__(self) -> None:
        self.artifacts: dict[str, ArtifactsOutput] = {}

    @override
    def register_artifact(self, artifact_input: ArtifactsInput) -> ArtifactsOutput:
        artifact_id = str(uuid4())
        output = ArtifactsOutput(
            stage_name=artifact_input.stage_name,
            task_name=artifact_input.task_name,
            artifact_id=artifact_id,
            artifact_name=artifact_input.artifact_name,
            artifact_type=artifact_input.artifact_type,
            artifact_path=artifact_input.artifact_path,
            version="1.0",
            pipeline_run_id=artifact_input.pipeline_run_id,
            created_at=artifact_input.created_at,
            metadata=artifact_input.metadata,
        )
        self.artifacts[artifact_id] = output
        return output

    @override
    def get_artifact(self, artifact_id: str) -> ArtifactsOutput | None:
        return self.artifacts.get(artifact_id)


class FakeDatasetManager(DatasetManagerBase):
    """In-memory dataset store implementing DatasetManagerBase."""

    def __init__(self, base_path: Path) -> None:
        super().__init__(base_path)
        self.saved_datasets: dict[Path, object] = {}
        self.requests: list[DatasetSaveRequest] = []

    @override
    def save_dataset(self, dataset: object, request: DatasetSaveRequest) -> Path:
        path = (
            self.base_path
            / request.dataset_layer
            / request.execution_date.isoformat()
            / request.dataset_name
            / request.pipeline_run_id
            / request.version
            / f"{request.dataset_name}.{request.format}"
        )
        self.saved_datasets[path] = dataset
        self.requests.append(request)
        return path

    @override
    def load_dataset(self, path: Path) -> object:
        if path not in self.saved_datasets:
            raise FileNotFoundError(f"Dataset not found at {path}")
        return self.saved_datasets[path]


class FakeTabularSourceReader(TabularSourceReaderBase):
    """In-memory reader returning a configured payload or raising an error."""

    def __init__(
        self,
        dataset: object | None = None,
        error: Exception | None = None,
    ) -> None:
        self._dataset = dataset if dataset is not None else {"rows": []}
        self._error = error
        self.calls: list[tuple[Path, str]] = []

    @override
    def read_source(self, source_path: Path, source_format: str = "csv") -> object:
        self.calls.append((source_path, source_format))
        if self._error is not None:
            raise self._error
        return self._dataset


class FakeTabularProfiler(TabularProfilerBase):
    """In-memory tabular profiler returning deterministic stats and types."""

    def __init__(
        self,
        missing_stats: dict[str, ColumnMissingStats] | None = None,
        column_types: dict[str, str] | None = None,
    ) -> None:
        self._missing_stats = missing_stats if missing_stats is not None else {}
        self._column_types = column_types if column_types is not None else {}

    @override
    def get_missing_stats(self, dataset: object) -> dict[str, ColumnMissingStats]:
        return self._missing_stats

    @override
    def get_column_types(self, dataset: object) -> dict[str, str]:
        return self._column_types


class FakeReportWriter(ReportWriterBase):
    """In-memory JSON report writer capturing report payloads."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.reports: dict[str, dict[str, object]] = {}

    @override
    def write_json_report(self, report_name: str, payload: dict[str, object]) -> Path:
        self.reports[report_name] = payload
        return self.base_dir / f"{report_name}.json"


class DummyTask(TaskBase):
    """Configurable test task for exercising StageBase and PipelineOrchestrator."""

    def __init__(
        self,
        name: str = "dummy_task",
        *,
        should_fail: bool = False,
        artifacts: dict[str, str] | None = None,
    ) -> None:
        super().__init__()
        self.name = name
        self.should_fail = should_fail
        self.artifacts = artifacts
        self.executed_with: list[str] = []

    @override
    def execute(self, context: PipelineContext) -> TaskExecutionResult:
        self.executed_with.append(context.pipeline_run_id)
        metadata = self._prepare_metadata(context, self.name)
        if self.should_fail:
            metadata.status = ExecutionStatus.FAILED
            metadata.error_message = "boom"
            metadata.end_at = datetime.now(UTC)
            raise RuntimeError("boom")

        metadata.status = ExecutionStatus.COMPLETED
        metadata.end_at = datetime.now(UTC)
        return TaskExecutionResult(
            metadata=metadata,
            output={"ok": True},
            artifacts=self.artifacts,
        )
