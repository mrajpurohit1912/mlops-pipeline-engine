from abc import ABC, abstractmethod
from pathlib import Path


class ParserBase(ABC):
    @abstractmethod
    def parse(self, config_path: Path) -> dict[str, object]:
        pass
