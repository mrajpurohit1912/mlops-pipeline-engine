from abc import ABC, abstractmethod
from pathlib import Path

from dynamic_mlops.domain.artifacts_core.models import ArtifactsInput, ArtifactsOutput


class ArtifactManagerBase(ABC):
    """
    Base Class for artifact manager.
    """

    @abstractmethod
    def register_artifact(self, artifact_input: ArtifactsInput) -> ArtifactsOutput:
        """
        Saves the artifact information to the artifact store.

        Args:
            artifact_input: An instance of ArtifactsInput containing artifact details.
        Returns:
            An ArtifactsOutput instance containing the registered artifact metadata.
        """
        ...

    @abstractmethod
    def get_artifact(self, artifact_id: str) -> ArtifactsOutput | None:
        """
        Retrieves the artifact information from the artifact store.

        Args:
            artifact_id: The unique identifier of the artifact to retrieve.
        Returns:
            An instance of ArtifactsOutput containing the retrieved artifact details.
        """
        ...


class ReportWriterBase(ABC):
    """Port for persisting structured task/stage report files."""

    @abstractmethod
    def write_json_report(self, report_name: str, payload: dict[str, object]) -> Path:
        """Persist a JSON-serializable report payload and return its file path."""
        ...
