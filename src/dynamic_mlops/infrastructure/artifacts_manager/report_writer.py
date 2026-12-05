import json
from pathlib import Path
from typing import override

from dynamic_mlops.domain.artifacts_core.base import ReportWriterBase


class LocalJsonReportWriter(ReportWriterBase):
    """Persists structured JSON reports under a configured artifacts directory."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir: Path = base_dir

    @override
    def write_json_report(self, report_name: str, payload: dict[str, object]) -> Path:
        report_path = self.base_dir / f"{report_name}.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=4)
        return report_path
