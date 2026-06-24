from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Request

from filmdrop.api.models.workflows import WorkflowDefinition, WorkflowDefinitions
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_definitions(
    request: Request,
    pagination_token: str | None = None,
    limit: int = 10,
) -> WorkflowDefinitions:
    state = cast(RequestState, request.state)
    return WorkflowDefinitions(
        _page=state.deployment.index.workflow_definitions.get_page(
            pagination_token,
            limit,
        ),
    )


@router.get(
    '/{workflow_definition_id}',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_definition(
    request: Request,
    workflow_definition_id: str,
) -> WorkflowDefinition:
    state = cast(RequestState, request.state)
    return state.deployment.index.workflow_definitions.get_item(workflow_definition_id)
