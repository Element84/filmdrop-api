import logging

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .context import set_request_context
from .exceptions import (
    APIError,
    RequestValidationError,
    api_error_handler,
    request_validation_error_handler,
)
from .proxy_headers import proxy_headers_middleware
from .request_state import RequestState
from .routers.root import router as root_router
from .settings import Settings
from .tags import Tags


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[RequestState]:
    async with RequestState(app, app.state.settings) as request_state:
        yield request_state


def get_app(
    settings: Settings | None = None,
    logger: logging.Logger | None = None,
) -> FastAPI:
    if settings is None:
        settings = Settings()

    if logger is None:
        logger = logging.getLogger(__name__)

    app: FastAPI = FastAPI(
        title=settings.api_title,
        description=settings.api_description,
        lifespan=lifespan,
        openapi_tags=Tags.metadata(),
        redirect_slashes=False,
    )

    app.middleware('http')(proxy_headers_middleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            s.strip() for s in settings.cors_allowed_origins.split(',') if s
        ],
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )
    app.middleware('http')(set_request_context)

    app.state.settings = settings
    app.state.logger = logger
    app.include_router(root_router)
    app.exception_handler(APIError)(api_error_handler)
    app.exception_handler(RequestValidationError)(request_validation_error_handler)

    return app
