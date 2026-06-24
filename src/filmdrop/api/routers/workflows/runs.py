from __future__ import annotations

import asyncio
import itertools
import json

from datetime import timedelta
from typing import cast

from cirrus.lib.enums import StateEnum
from cirrus.lib.utils import get_client
from fastapi import APIRouter, Query, Request

from filmdrop.api.exceptions import NotFoundError
from filmdrop.api.models.records import RecordsPage
from filmdrop.api.models.run_events import WorkflowRunEvents
from filmdrop.api.models.workflows import (
    WorkflowRun,
    WorkflowRunDefinition,
    WorkflowRunPayload,
    WorkflowRuns,
)
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


ALL_STATES = set(StateEnum)


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_runs(
    request: Request,
    pagination_token: str | None = None,
    limit: int = 10,
    workflow_ids: list[str] = Query(default_factory=list),  # noqa: B008
    since: timedelta = timedelta(hours=24),
    state: list[StateEnum] = Query(default_factory=list),  # noqa: B008
) -> WorkflowRuns:
    _state = cast(RequestState, request.state)

    workflows = (
        tuple(
            _state.deployment.index.workflows.get_item(workflow_id)
            for workflow_id in workflow_ids
        )
        if workflow_ids
        else _state.deployment.index.workflows.values
    )

    query_limit = limit
    if len(workflows) == 1:
        query_limit += 1

    states: set[StateEnum | None] = set(state)
    if not states or states == ALL_STATES:
        states = {None}

    async with asyncio.TaskGroup() as tg:
        tasks = [
            tg.create_task(
                asyncio.to_thread(
                    _state.deployment.cirrus.get_workflow_items,
                    collections=workflow.source.id,
                    workflow=workflow._definition_id,
                    state=state,
                    since=since,
                    limit=query_limit,
                    nextkey=pagination_token,
                ),
            )
            for workflow in workflows
            for state in states
        ]

    items_iter = itertools.chain.from_iterable(task.result()['items'] for task in tasks)
    runs = [WorkflowRun.model_validate(item) for item in items_iter]

    last_payload_id = None
    if len(workflows) > 1:
        runs = sorted(runs, key=lambda r: r.updated, reverse=True)[:limit]
    elif len(runs) >= query_limit:
        runs = runs[:-1]
        last_payload_id = runs[-1].payload_id

    return WorkflowRuns(
        _page=RecordsPage(
            records=runs,
            pagination_token=last_payload_id,
            limit=limit,
        ),
    )


# Order matters, more explicit paths must come before the less explicit run
# path. Reason is the `workflow_id` being notated with `path`, which makes the
# match greedily consume the more specifc paths if they are registered after.
@router.get(
    '/{workflow_id:path}/{run_id}/events',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_run_events(
    request: Request,
    workflow_id: str,
    run_id: str,
) -> WorkflowRunEvents:
    state = cast(RequestState, request.state)
    workflow = state.deployment.index.workflows.get_item(workflow_id)
    wr = WorkflowRun.model_validate(
        (
            await asyncio.to_thread(
                state.deployment.cirrus.get_workflow_item,
                collections=workflow.source.id,
                workflow_name=workflow._definition_id,
                itemids=run_id,
            )
        )['item'],
    )
    # TODO: paginate response (requires cirrus changes)
    return WorkflowRunEvents.model_validate(
        await asyncio.to_thread(
            state.deployment.cirrus.get_execution_events,
            wr.executions[-1],
        ),
    )


@router.get(
    '/{workflow_id:path}/{run_id}/definition',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_run_definition(
    request: Request,
    workflow_id: str,
    run_id: str,
) -> WorkflowRunDefinition:
    state = cast(RequestState, request.state)
    workflow = state.deployment.index.workflows.get_item(workflow_id)
    wr = WorkflowRun.model_validate(
        (
            await asyncio.to_thread(
                state.deployment.cirrus.get_workflow_item,
                collections=workflow.source.id,
                workflow_name=workflow._definition_id,
                itemids=run_id,
            )
        )['item'],
    )
    return await asyncio.to_thread(
        WorkflowRunDefinition.from_run_details,
        workflow_id=workflow_id,
        run_id=run_id,
        execution_arn=wr.executions[-1],
        session=state.boto3_session,
    )


@router.get(
    '/{workflow_id:path}/{run_id}/input',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_run_input_payload(
    request: Request,
    workflow_id: str,
    run_id: str,
) -> WorkflowRunPayload:
    state = cast(RequestState, request.state)
    workflow = state.deployment.index.workflows.get_item(workflow_id)
    wr = WorkflowRun.model_validate(
        (
            await asyncio.to_thread(
                state.deployment.cirrus.get_workflow_item,
                collections=workflow.source.id,
                workflow_name=workflow._definition_id,
                itemids=run_id,
            )
        )['item'],
    )

    if wr.input_payload_url is None:
        raise NotFoundError('Input payload not available for this run')

    s3 = get_client('s3', session=state.boto3_session)
    try:
        resp = s3.get_object(
            Bucket=wr.input_payload_url.bucket,
            Key=wr.input_payload_url.key,
        )
    except s3.exceptions.NoSuchKey:
        raise NotFoundError('Input payload not found in S3') from None
    payload = json.loads(resp['Body'].read())

    return WorkflowRunPayload(
        payload=payload,
        workflow_id=workflow_id,
        run_id=run_id,
        payload_type='input',
    )


@router.get(
    '/{workflow_id:path}/{run_id}/output',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_run_output_payload(
    request: Request,
    workflow_id: str,
    run_id: str,
) -> WorkflowRunPayload:
    state = cast(RequestState, request.state)
    workflow = state.deployment.index.workflows.get_item(workflow_id)
    wr = WorkflowRun.model_validate(
        (
            await asyncio.to_thread(
                state.deployment.cirrus.get_workflow_item,
                collections=workflow.source.id,
                workflow_name=workflow._definition_id,
                itemids=run_id,
            )
        )['item'],
    )

    if wr.output_payload_url is None:
        raise NotFoundError('Output payload not available for this run')

    s3 = get_client('s3', session=state.boto3_session)
    try:
        resp = s3.get_object(
            Bucket=wr.output_payload_url.bucket,
            Key=wr.output_payload_url.key,
        )
    except s3.exceptions.NoSuchKey:
        raise NotFoundError('Output payload not found in S3') from None
    payload = json.loads(resp['Body'].read())

    return WorkflowRunPayload(
        payload=payload,
        workflow_id=workflow_id,
        run_id=run_id,
        payload_type='output',
    )


# This endpoint being the one with the less explicit run path
@router.get(
    '/{workflow_id:path}/{run_id}',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_run(
    request: Request,
    workflow_id: str,
    run_id: str,
) -> WorkflowRun:
    state = cast(RequestState, request.state)
    workflow = state.deployment.index.workflows.get_item(workflow_id)
    return WorkflowRun.model_validate(
        (
            await asyncio.to_thread(
                state.deployment.cirrus.get_workflow_item,
                collections=workflow.source.id,
                workflow_name=workflow._definition_id,
                itemids=run_id,
            )
        )['item'],
    )
