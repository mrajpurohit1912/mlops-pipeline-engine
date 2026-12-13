import json
from pathlib import Path

import pytest
import yaml

from dynamic_mlops.domain.config_parser.base import ParserBase
from dynamic_mlops.infrastructure.config_parser.factory import ConfigParserFactory
from dynamic_mlops.infrastructure.config_parser.parsers import JsonParser, YamlParser


@pytest.mark.contract
@pytest.mark.parametrize(
    ("ext", "parser_cls"),
    [
        ("yaml", YamlParser),
        ("json", JsonParser),
    ],
)
def test_config_parser_factory_returns_expected_adapter(
    ext: str, parser_cls: type[ParserBase]
) -> None:
    parser = ConfigParserFactory.get_parser(ext)
    assert isinstance(parser, ParserBase)
    assert isinstance(parser, parser_cls)


@pytest.mark.contract
def test_config_parser_factory_rejects_unsupported_type() -> None:
    with pytest.raises(ValueError, match="Unsupported config parser type"):
        ConfigParserFactory.get_parser("toml")


@pytest.mark.contract
@pytest.mark.parametrize("fmt", ["yaml", "json"])
def test_parser_adapters_parse_valid_and_reject_non_mapping(
    tmp_path: Path, fmt: str
) -> None:
    payload: dict[str, object] = {"environment": "dev", "data": {"name": "titanic"}}
    valid_path = tmp_path / f"config.{fmt}"
    list_path = tmp_path / f"invalid.{fmt}"

    if fmt == "yaml":
        valid_path.write_text(yaml.safe_dump(payload), encoding="utf-8")
        list_path.write_text("- item1\n- item2\n", encoding="utf-8")
    else:
        valid_path.write_text(json.dumps(payload), encoding="utf-8")
        list_path.write_text(json.dumps(["item1", "item2"]), encoding="utf-8")

    parser = ConfigParserFactory.get_parser(fmt)

    assert parser.parse(valid_path) == payload
    with pytest.raises(ValueError, match="Expected"):
        parser.parse(list_path)
