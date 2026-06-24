import base64

from collections.abc import Iterator

import pytest

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from filmdrop.api.auth import basic_auth

USERNAME = 'joe'
PASSWORD = '1234'  # noqa: S105


def construct_basic_auth_headers(username: str, password: str) -> dict[str, str]:
    credentials = f'{username}:{password}'
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    return {'Authorization': f'Basic {encoded_credentials}'}


class Settings(BaseModel):
    username: str
    password: str


@pytest.fixture
def basic_auth_test_client() -> Iterator[TestClient]:
    app = FastAPI(
        dependencies=[
            Depends(
                basic_auth(
                    'username',
                    'password',
                ),
            ),
        ],
    )
    app.state.settings = Settings(
        username=USERNAME,
        password=PASSWORD,
    )

    @app.get('/')
    def root() -> None:
        return

    with TestClient(app) as client:
        yield client


def test_basic_auth_success(
    basic_auth_test_client: TestClient,
) -> None:
    resp = basic_auth_test_client.get(
        '/',
        headers=construct_basic_auth_headers(USERNAME, PASSWORD),
    )
    assert resp.status_code == 200


def test_basic_auth_bad_password(
    basic_auth_test_client: TestClient,
) -> None:
    resp = basic_auth_test_client.get(
        '/',
        headers=construct_basic_auth_headers(USERNAME, 'wrong'),
    )
    assert resp.status_code == 401


def test_basic_auth_bad_username(
    basic_auth_test_client: TestClient,
) -> None:
    resp = basic_auth_test_client.get(
        '/',
        headers=construct_basic_auth_headers('wrong', PASSWORD),
    )
    assert resp.status_code == 401


def test_basic_auth_bad_everything(
    basic_auth_test_client: TestClient,
) -> None:
    resp = basic_auth_test_client.get(
        '/',
        headers=construct_basic_auth_headers('wrong', 'bad'),
    )
    assert resp.status_code == 401
