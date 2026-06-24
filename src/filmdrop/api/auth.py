"""
Basic authentication dependencies that can be included on an app or router.

For example, use this on a router like so:

    router = APIRouter(
        dependencies=[
            Depends(
                basic_auth(
                    "basic_username",
                    "basic_password",
                ),
            ),
        ],
    )

The string args passed to `basic_auth` like `basic_username` and
`basic_password` here must be declared in the application settings.
"""

from __future__ import annotations

import secrets

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

basic_auth_creds = Annotated[HTTPBasicCredentials, Depends(HTTPBasic())]


def check_basic_auth_creds(
    input_username: str,
    input_password: str,
    correct_username: str,
    correct_password: str,
) -> None:
    input_username_bytes = input_username.encode('utf8')
    input_password_bytes = input_password.encode('utf8')
    correct_username_bytes = correct_username.encode('utf8')
    correct_password_bytes = correct_password.encode('utf8')

    is_correct_username = secrets.compare_digest(
        input_username_bytes,
        correct_username_bytes,
    )
    is_correct_password = secrets.compare_digest(
        input_password_bytes,
        correct_password_bytes,
    )

    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect username or password',
            headers={'WWW-Authenticate': 'Basic'},
        )


def basic_auth(
    username_setting: str,
    password_setting: str,
) -> Callable[[Request, basic_auth_creds], None]:
    def checker(
        request: Request,
        creds: basic_auth_creds,
    ) -> None:
        username: str = getattr(request.app.state.settings, username_setting)
        password: str = getattr(request.app.state.settings, password_setting)
        check_basic_auth_creds(
            creds.username,
            creds.password,
            username,
            password,
        )

    return checker
