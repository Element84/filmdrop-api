from __future__ import annotations

import asyncio

from datetime import datetime, timedelta
from typing import cast

from fastapi import APIRouter, Request

from filmdrop.api.exceptions import ValidationError
from filmdrop.api.models.records import RecordsPage
from filmdrop.api.models.workflows import WorkflowMetric, WorkflowMetrics
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


def cloudwatch_metric_period(
    start_time: datetime,
    bin_size: timedelta,
    check: bool = False,
) -> timedelta:
    """Given the start time and requested bin size, return a bin size which is
    acceptable by the cloudwatch rules (as read today 2026-02-02 @
    https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatch/client/get_metric_data.html):

    - `start_time` less than 3 hours - Use a multiple of 1 second.
    - `start_time` between 3 hours and 15 days ago - Use a multiple of 60 seconds.
    - `start_time` between 15 and 63 days ago - Use a multiple of 300 seconds.
    - `start_time` greater than 63 days ago - Use a multiple of 3600 seconds.

    Raises:
       ValidationError - if `check=True` and provided bin_size is not acceptable to
                         CloudWatch.
    """
    age = (datetime.now(tz=start_time.tzinfo) - start_time).total_seconds()
    if age < 10800:
        multiplier = 1
    elif age < 1296000:
        multiplier = 60
    elif age < 5443200:
        multiplier = 300
    else:
        multiplier = 3600

    bins = max(1, int(bin_size.total_seconds() // multiplier))

    cw_period = timedelta(seconds=bins * multiplier)

    if check and cw_period != bin_size:
        raise ValidationError(
            f'bin_size for metrics that are {timedelta(seconds=age).days} days '
            f'old must have a duration that is a multiple of {multiplier} seconds, '
            'as an ISO-8601 duration.  '
            '(see https://boto3.amazonaws.com/v1/documentation/api/latest/reference/'
            'services/cloudwatch/client/get_metric_data.html)',
        )
    return cw_period


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_metrics_aggregated(
    request: Request,
    start_time: datetime,
    end_time: datetime,
    bin_size: timedelta | None = None,
) -> WorkflowMetrics:
    _state = cast(RequestState, request.state)

    if bin_size is None:
        # assume the request is for a summary of the given time frame.
        bin_size = cloudwatch_metric_period(start_time, end_time - start_time)
    else:
        cloudwatch_metric_period(start_time, bin_size, check=True)

    metrics = [
        WorkflowMetric.model_validate(metric)
        for metric in (
            await asyncio.to_thread(
                _state.deployment.metric_reader.aggregated_by_event_type,
                start_time=start_time,
                end_time=end_time,
                period=int(bin_size.total_seconds()),
            )
        )
    ]

    return WorkflowMetrics(
        _page=RecordsPage(
            records=metrics,
            pagination_token=None,
            limit=len(metrics),
        ),
    )


@router.get(
    '/{workflow_id:path}',
    tags=[Tags.WORKFLOWS],
)
async def get_workflows_metrics_by_workflow(
    request: Request,
    workflow_id: str,
    start_time: datetime,
    end_time: datetime,
    bin_size: timedelta | None = None,
) -> WorkflowMetrics:
    _state = cast(RequestState, request.state)

    if bin_size is None:
        # assume the request is for a summary of the given time frame.
        bin_size = cloudwatch_metric_period(start_time, end_time - start_time)
    else:
        cloudwatch_metric_period(start_time, bin_size, check=True)

    definition_id = _state.deployment.index.workflows.get_item(
        workflow_id,
    )._definition_id
    # TODO: post-MVP this needs to be updated to use the `workflow_id`
    #       instead of `definition_id`.  For MVP, no definitions are reused for
    #       different sources, so this is sufficient for now.
    #
    #       In order to move to metrics by workflow_id (source + definition), we need to
    #       update the cirrus workflow metric filters to have both source and definition
    #       as dimensions.  Currently, only definition is a dimension.
    metrics = [
        WorkflowMetric.model_validate(metric)
        for metric in (
            await asyncio.to_thread(
                _state.deployment.metric_reader.aggregated_for_specified_workflows,
                workflows=[definition_id],
                start_time=start_time,
                end_time=end_time,
                period=int(bin_size.total_seconds()),
            )
        )[0]['metrics']
    ]

    return WorkflowMetrics(
        _page=RecordsPage(
            records=metrics,
            pagination_token=None,
            limit=len(metrics),
        ),
    )
