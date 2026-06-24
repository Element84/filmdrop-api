from pathlib import Path

import pytest

from pydantic import TypeAdapter, ValidationError

from filmdrop.api.config.api_config import APIConfig
from filmdrop.api.config.types import ConfigFileSetting

from .config import CONFIG, META


def test_api_config() -> None:
    APIConfig.model_validate(CONFIG)


def test_api_config_empty() -> None:
    with pytest.raises(ValidationError, match='1 validation error for APIConfig'):
        APIConfig.model_validate({})


def test_api_config_bad() -> None:
    with pytest.raises(
        ValidationError,
        match='Input should be a valid dictionary or instance',
    ):
        APIConfig.model_validate(1234)


def test_api_config_only_meta() -> None:
    APIConfig.model_validate({'meta': META})


def test_api_config_from_dict() -> None:
    APIConfig.from_dict(CONFIG)


def test_api_config_from_file(test_config: Path) -> None:
    APIConfig.from_file(test_config)


def test_api_config_from_file_via_setting(test_config: Path) -> None:
    setting: ConfigFileSetting = TypeAdapter(
        ConfigFileSetting,
    ).validate_python(test_config)
    APIConfig.from_setting(setting)


def test_api_config_from_setting_unsupported_scheme() -> None:
    scheme = 'notsupported'
    setting: ConfigFileSetting = TypeAdapter(
        ConfigFileSetting,
    ).validate_python(f'{scheme}:some/path/to/nowhere')
    match = f"Config URL scheme currently unsupported: '{scheme}'"

    with pytest.raises(ValueError, match=match):
        APIConfig.from_setting(setting)
