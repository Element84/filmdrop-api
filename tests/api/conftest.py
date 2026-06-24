import json

from collections.abc import Iterator
from pathlib import Path

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from filmdrop.api.app import get_app
from filmdrop.api.settings import Settings

from .config.config import CONFIG


@pytest.fixture
def test_config(tmp_path: Path) -> Path:
    config_file = tmp_path / 'config.json'
    config_file.write_text(json.dumps(CONFIG))
    return config_file


@pytest.fixture
def test_settings(test_config: Path) -> Settings:
    return Settings(config_file=test_config)


@pytest.fixture
def test_app(test_settings) -> FastAPI:
    return get_app(settings=test_settings)


@pytest.fixture
def test_client(test_app) -> Iterator[TestClient]:
    with TestClient(test_app) as client:
        yield client
