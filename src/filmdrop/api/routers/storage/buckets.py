from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Request

from filmdrop.api.models.storage import Bucket, Buckets
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


@router.get(
    '',
    tags=[Tags.STORAGE],
)
def get_storage_buckets(
    request: Request,
    pagination_token: str | None = None,
    limit: int = 10,
) -> Buckets:
    state = cast(RequestState, request.state)
    return Buckets(
        _page=state.deployment.index.buckets.get_page(pagination_token, limit),
    )


@router.get(
    '/{bucket_name}',
    tags=[Tags.STORAGE],
)
async def get_storage_bucket(request: Request, bucket_name: str) -> Bucket:
    state = cast(RequestState, request.state)
    return state.deployment.index.buckets.get_item(bucket_name)
