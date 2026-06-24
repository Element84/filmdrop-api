from __future__ import annotations

from fastapi import APIRouter, Request

from filmdrop.api.models.storage import StorageLandingPage
from filmdrop.api.tags import Tags

from .buckets import router as buckets_router

router: APIRouter = APIRouter()

LANDING_PAGE = StorageLandingPage()


@router.get(
    '',
    tags=[Tags.STORAGE],
)
def get_storage_landing_page(request: Request) -> StorageLandingPage:
    return LANDING_PAGE


router.include_router(buckets_router, prefix='/buckets')
