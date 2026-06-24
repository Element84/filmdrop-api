from __future__ import annotations

from functools import cache

from fastapi import APIRouter, Request

from filmdrop.api.models.root import HealthStatus, RootLandingPage, VersionInfo
from filmdrop.api.tags import Tags

from .collections import router as collections_router
from .storage import router as storage_router
from .workflows import router as workflows_router

router: APIRouter = APIRouter()
VERSION_INFO = VersionInfo()


@cache
def gen_landing_page(title: str, description: str) -> RootLandingPage:
    return RootLandingPage(title=title, description=description)


@router.get(
    '/',
    tags=[Tags.ROOT],
)
def get_landing_page(request: Request) -> RootLandingPage:
    return gen_landing_page(
        title=request.app.state.settings.api_title,
        description=request.app.state.settings.api_description,
    )


@router.get(
    '/health',
    tags=[Tags.ROOT],
)
def get_health() -> HealthStatus:
    return HealthStatus()


@router.get(
    '/version',
    tags=[Tags.ROOT],
)
def get_version() -> VersionInfo:
    return VERSION_INFO


router.include_router(collections_router, prefix='/collections')
router.include_router(storage_router, prefix='/storage')
router.include_router(workflows_router, prefix='/workflows')
