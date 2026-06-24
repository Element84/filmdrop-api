from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Request

from filmdrop.api.models.collections import Collection, Collections
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


@router.get(
    '',
    tags=[Tags.COLLECTIONS],
)
def get_collections(
    request: Request,
    pagination_token: str | None = None,
    limit: int = 10,
) -> Collections:
    state = cast(RequestState, request.state)
    return Collections(
        _page=state.deployment.index.collections.get_page(pagination_token, limit),
    )


@router.get(
    '/{collection_id}',
    tags=[Tags.COLLECTIONS],
)
def get_collection(request: Request, collection_id: str) -> Collection:
    state = cast(RequestState, request.state)
    return state.deployment.index.collections.get_item(collection_id)
