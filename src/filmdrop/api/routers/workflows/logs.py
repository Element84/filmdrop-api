from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Query, Request

from filmdrop.api.models.logs import (
    BatchTaskLogParams,
    LambdaTaskLogParams,
    WorkflowTaskLogs,
    WorkflowTaskLogsLandingPage,
)

from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

LANDING_PAGE = WorkflowTaskLogsLandingPage()

router: APIRouter = APIRouter()


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_logs_landing_page() -> WorkflowTaskLogsLandingPage:
    return LANDING_PAGE


# TODO: will return a nextToken even if there are no logs.
#  Perhaps has the same problem as batch, next with no next page.
#  Need to fix in cirrus.
@router.get(
    '/lambda',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_logs_lambda(
    request: Request,
    task_log_params: Annotated[LambdaTaskLogParams, Query()],
) -> WorkflowTaskLogs:
    state = cast(RequestState, request.state)

    return await task_log_params.get_logs(state.deployment.cirrus)


# TODO: will return a nextToken even if there's no next page.
#   Need to fix in cirrus.
@router.get(
    '/batch',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_logs_batch(
    request: Request,
    task_log_params: Annotated[BatchTaskLogParams, Query()],
) -> WorkflowTaskLogs:
    state = cast(RequestState, request.state)
    return await task_log_params.get_logs(state.deployment.cirrus)
