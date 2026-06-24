from __future__ import annotations

import fnmatch

from collections.abc import Callable
from typing import cast

from fastapi import APIRouter, Query, Request

from filmdrop.api.config.sources import S3Trigger, SNSTrigger
from filmdrop.api.models.sources import Source, Sources
from filmdrop.api.request_state import RequestState
from filmdrop.api.tags import Tags

router: APIRouter = APIRouter()


def source_filter(  # noqa: C901
    trigger_types: list[str],
    buckets: list[str],
    match_object_prefix: str | None,
    sns_topic_arns: list[str],
) -> Callable[[Source], bool]:
    def _filter(source: Source) -> bool:  # noqa: C901
        trigger = source.trigger

        if trigger_types and source.trigger.type not in trigger_types:
            return False

        if buckets or match_object_prefix:
            # these only apply to S3Triggers
            if not isinstance(trigger, S3Trigger):
                return False

            if buckets and trigger.bucket not in buckets:
                return False

            if match_object_prefix:
                try:
                    matched = fnmatch.fnmatch(
                        match_object_prefix,
                        trigger.filter,
                    )
                # defense against invalid filter patterns
                except TypeError:
                    matched = False

                if not matched:
                    return False

        if sns_topic_arns:
            # this only applies to SNSTriggers
            if not isinstance(trigger, SNSTrigger):
                return False

            if trigger.arn not in sns_topic_arns:
                return False

        return True

    return _filter


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_sources(
    request: Request,
    pagination_token: str | None = None,
    trigger_type: list[str] = Query(default_factory=list),  # noqa: B008
    bucket: list[str] = Query(default_factory=list),  # noqa: B008
    match_object_prefix: str | None = None,
    sns_topic_arn: list[str] = Query(default_factory=list),  # noqa: B008
    limit: int = 10,
) -> Sources:
    state = cast(RequestState, request.state)
    predicate = (
        source_filter(
            trigger_type,
            bucket,
            match_object_prefix,
            sns_topic_arn,
        )
        if trigger_type or bucket or match_object_prefix or sns_topic_arn
        else None
    )
    return Sources(
        _page=state.deployment.index.sources.get_page(
            pagination_token,
            limit,
            predicate=predicate,
        ),
    )


@router.get(
    '/{source_id}',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_source(request: Request, source_id: str) -> Source:
    state = cast(RequestState, request.state)
    return state.deployment.index.sources.get_item(source_id)
