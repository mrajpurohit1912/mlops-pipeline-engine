import json
from pathlib import Path
from typing import override

import yaml

from dynamic_mlops.domain.config_parser.base import ParserBase


class YamlParser(ParserBase):
    @override
    def parse(self, config_path: Path) -> dict[str, object]:
        with open(config_path, encoding="utf-8") as f:
            config_content: object = yaml.safe_load(f)
        if not isinstance(config_content, dict):
            raise ValueError(f"Expected mapping in YAML config: {config_path}")
        return {str(k): v for k, v in config_content.items()}


class JsonParser(ParserBase):
    @override
    def parse(self, config_path: Path) -> dict[str, object]:
        with open(config_path, encoding="utf-8") as f:
            config_content: object = json.load(f)
        if not isinstance(config_content, dict):
            raise ValueError(f"Expected JSON object in config: {config_path}")
        return {str(k): v for k, v in config_content.items()}
