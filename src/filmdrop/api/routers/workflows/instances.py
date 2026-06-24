from __future__ import annotations

from collections.abc import Callable
from typing import cast

from fastapi import APIRouter, Query, Request

from filmdrop.api.models.workflows import Workflow, Workflows
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


def workflow_filter(
    source_ids: list[str],
    definition_ids: list[str],
    collection_ids: list[str],
) -> Callable[[Workflow], bool]:
    def _filter(workflow: Workflow) -> bool:
        if source_ids and workflow.source.id not in source_ids:
            return False

        if definition_ids and workflow._definition_id not in definition_ids:
            return False

        if collection_ids:
            has_collection = False
            for collection_matcher in workflow.output_collections:
                if collection_matcher.collection.id in collection_ids:
                    has_collection = True
                    break

            if not has_collection:
                return False

        return True

    return _filter


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_instances(
    request: Request,
    pagination_token: str | None = None,
    source_id: list[str] = Query(default_factory=list),  # noqa: B008
    definition_id: list[str] = Query(default_factory=list),  # noqa: B008
    collection_id: list[str] = Query(default_factory=list),  # noqa: B008
    limit: int = 10,
) -> Workflows:
    state = cast(RequestState, request.state)
    predicate = (
        workflow_filter(source_id, definition_id, collection_id)
        if source_id or definition_id or collection_id
        else None
    )
    return Workflows(
        _page=state.deployment.index.workflows.get_page(
            pagination_token,
            limit,
            predicate=predicate,
        ),
    )


@router.get(
    '/{workflow_id:path}',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_instance(request: Request, workflow_id: str) -> Workflow:
    state = cast(RequestState, request.state)
    return state.deployment.index.workflows.get_item(workflow_id)
