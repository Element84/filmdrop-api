from __future__ import annotations

import urllib.parse

from datetime import datetime
from functools import cached_property
from typing import Annotated, Any, Self

import boto3

from cirrus.lib.enums import StateEnum, WFEventType
from cirrus.lib.utils import get_client
from cirrus.management.deployment import Deployment as CirrusDeployment
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    Json,
    computed_field,
    model_validator,
)
from pydantic_extra_types.s3 import S3Path

from filmdrop.api.config.collections import CollectionMatcher
from filmdrop.api.config.sources import Source as ConfigSource
from filmdrop.api.config.workflow_definitions import (
    WorkflowDefinition as ConfigWorkflowDefinition,
)
from filmdrop.api.config.workflows import Workflow as ConfigWorkflow
from filmdrop.api.config.workflows import WorkflowParameters
from filmdrop.api.exceptions import NotFoundError

from .collections import Collection
from .link import Link
from .records import Records


class WorkflowsLandingPage(BaseModel):
    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            Link(
                href=lambda request: request.url_for('get_workflows_instances'),
                rel='workflows_instances',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_runs'),
                rel='workflows_runs',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_metrics_aggregated',
                ),
                rel='workflows_metrics',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_sources'),
                rel='workflows_sources',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_definitions'),
                rel='workflows_definitions',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_logs_landing_page'),
                rel='workflows_logs',
                type='application/json',
            ),
        ]


class WorkflowSource(BaseModel):
    id: str
    name: str

    @classmethod
    def from_config_model(cls, model: ConfigSource) -> Self:
        return cls(
            id=model.id,
            name=model.name,
        )


class Workflow(BaseModel, frozen=True):
    id: str
    name: str
    description: str | None = None
    source: WorkflowSource
    output_collections: list[CollectionMatcher[Collection]]
    parameters: WorkflowParameters
    _definition_id: str

    def __init__(self, *, _definition_id: str, **kwargs) -> None:
        super().__init__(**kwargs)
        object.__setattr__(self, '_definition_id', _definition_id)

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(
                lambda request: request.url_for(
                    'get_workflows_instance',
                    workflow_id=urllib.parse.quote_plus(self.id),
                ),
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_runs',
                ).include_query_params(workflow_id=self.id),
                rel='runs',
                type='application/json',
            ),
            Link(
                href=lambda request: str(
                    request.url_for(
                        'get_workflows_definition',
                        workflow_definition_id=urllib.parse.quote_plus(
                            self._definition_id,
                        ),
                    ),
                ),
                rel='definition',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_metrics_by_workflow',
                    workflow_id=urllib.parse.quote_plus(self.id),
                ),
                rel='metrics',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_source',
                    source_id=self.source.id,
                ),
                rel='source',
                type='application/json',
            ),
        ]

    @classmethod
    def from_config_model(cls, model: ConfigWorkflow) -> Self:
        return cls(
            id=f'{model.source.id}/workflow-{model.definition.id}',
            name=model.display_name,
            description=model.description,
            source=WorkflowSource.from_config_model(model.source),
            # This transformation is a bit hokey, the point is to convert the
            # ConfigCollecton type to the Collection type to have a model with
            # links. I think there must be a much better way to handle this
            # use-case, but this was the best I could figure without invasive
            # changes. We may want to have a different model for these
            # collection matcher collections, one that has only the self link.
            # Doing so might eliminate the unappealing duplication of the
            # collections objects. Or, maybe, we just need a better way to
            # reproject the config models into something with links, as needed.
            # I'm not quite sure.
            output_collections=[cm.model_dump() for cm in model.collection_matchers],
            parameters=model.parameters,
            _definition_id=model.definition.id,
        )


class Workflows(Records[str, Workflow], records_alias='workflows'):
    def add_links(self) -> list[Link]:
        return [
            Link(
                href=lambda request: request.url_for('get_workflows_runs'),
                rel='runs',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_metrics_aggregated',
                ),
                rel='metrics',
                type='application/json',
            ),
        ]


class WorkflowDefinition(BaseModel):
    id: str
    name: str
    description: str | None = None
    definition: Json[Any]
    created_at: datetime

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(
                lambda request: request.url_for(
                    'get_workflows_definition',
                    workflow_definition_id=urllib.parse.quote_plus(self.id),
                ),
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_instances',
                ).include_query_params(
                    definition_id=self.id,
                ),
                rel='workflows_instances',
                type='application/json',
            ),
        ]

    @classmethod
    def from_config_model(
        cls,
        model: ConfigWorkflowDefinition,
        cirrus_deployment: CirrusDeployment,
    ) -> Self:
        # TODO: better error handling
        aws_resp = cirrus_deployment.get_workflow_definition(model.id)
        created_at = aws_resp['creationDate']
        definition = aws_resp['definition']

        return cls(
            id=model.id,
            name=model.name,
            description=model.description,
            created_at=created_at,
            definition=definition,
        )


class WorkflowDefinitions(
    Records[str, WorkflowDefinition],
    records_alias='workflows_definitions',
):
    pass


class WorkflowRunDefinition(BaseModel):
    definition: Json[Any]
    execution_arn: str
    run_id: str = Field(exclude=True)
    workflow_id: str = Field(exclude=True)

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(
                lambda request: request.url_for(
                    'get_workflows_run_definition',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                    run_id=urllib.parse.quote_plus(self.run_id),
                ),
            ),
        ]

    @classmethod
    def from_run_details(
        cls,
        workflow_id: str,
        run_id: str,
        execution_arn: str,
        session: boto3.Session,
    ) -> Self:
        sfn = get_client('stepfunctions', session=session)

        try:
            resp = sfn.describe_state_machine_for_execution(executionArn=execution_arn)
        except (
            sfn.exceptions.ExecutionDoesNotExist,
            sfn.exceptions.InvalidArn,
        ):
            raise NotFoundError('Run definition could not be resolved') from None

        return cls(
            execution_arn=execution_arn,
            definition=resp['definition'],
            run_id=run_id,
            workflow_id=workflow_id,
        )


class WorkflowRunPayload(BaseModel):
    payload: dict[str, Any]
    workflow_id: str = Field(exclude=True)
    run_id: str = Field(exclude=True)
    payload_type: str = Field(exclude=True)  # "input" or "output"

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(
                href=lambda request: request.url_for(
                    f'get_workflows_run_{self.payload_type}_payload',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                    run_id=urllib.parse.quote_plus(self.run_id),
                ),
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_run',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                    run_id=urllib.parse.quote_plus(self.run_id),
                ),
                rel='run',
                type='application/json',
            ),
        ]


def trim_execution_arns(urls: list[str]) -> list[str]:
    return [url[url.index('arn:aws:states') :] for url in urls]


class WorkflowRun(BaseModel):
    source_id: str  # collections
    workflow_definition_id: str  # workflow
    run_id: str  # items
    payload_id: str
    input_payload_url: S3Path | None = Field(default=None, exclude=True)
    output_payload_url: S3Path | None = Field(default=None, exclude=True)
    state: StateEnum
    claimed_at: datetime
    created: datetime
    updated: datetime
    # TODO: why is this a list of hrefs???
    executions: Annotated[list[str], AfterValidator(trim_execution_arns)]
    last_error: str | None = None

    @model_validator(mode='before')
    @classmethod
    def api_item_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if 'collections' in data:
            data['source_id'] = data.pop('collections')

        if 'workflow' in data:
            data['workflow_definition_id'] = data.pop('workflow')

        if 'items' in data:
            data['run_id'] = data.pop('items')

        return data

    @computed_field
    @cached_property
    def workflow_id(self) -> str:
        return f'{self.source_id}/workflow-{self.workflow_definition_id}'

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        links = [
            Link.root_link(),
            Link.self_link(
                href=lambda request: request.url_for(
                    'get_workflows_run',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                    run_id=urllib.parse.quote_plus(self.run_id),
                ),
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_instance',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                ),
                rel='workflow',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_run_events',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                    run_id=urllib.parse.quote_plus(self.run_id),
                ),
                rel='events',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_run_definition',
                    workflow_id=urllib.parse.quote_plus(self.workflow_id),
                    run_id=urllib.parse.quote_plus(self.run_id),
                ),
                rel='definition',
                type='application/json',
            ),
        ]

        if self.input_payload_url is not None:
            links.append(
                Link(
                    href=lambda request: request.url_for(
                        'get_workflows_run_input_payload',
                        workflow_id=urllib.parse.quote_plus(self.workflow_id),
                        run_id=urllib.parse.quote_plus(self.run_id),
                    ),
                    rel='input_payload',
                    type='application/json',
                ),
            )

        if self.output_payload_url is not None:
            links.append(
                Link(
                    href=lambda request: request.url_for(
                        'get_workflows_run_output_payload',
                        workflow_id=urllib.parse.quote_plus(self.workflow_id),
                        run_id=urllib.parse.quote_plus(self.run_id),
                    ),
                    rel='output_payload',
                    type='application/json',
                ),
            )

        return links


class WorkflowRuns(Records[str, WorkflowRun], records_alias='runs'):
    pass


class WorkflowMetric(BaseModel):
    start_period: str
    duration: int  # in seconds
    events: dict[WFEventType, int]  # Count of each event type observed

    @model_validator(mode='before')
    @classmethod
    def metric_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if 'period' in data:
            data['start_period'] = data.pop('period')

        if 'interval' in data:
            data['duration'] = data.pop('interval')

        return data


class WorkflowMetrics(Records[str, WorkflowMetric], records_alias='metrics'):
    pass


class WorkflowTaskLogsLandingPage(BaseModel):
    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            Link(
                href=lambda request: request.url_for('get_workflows_logs_lambda'),
                rel='workflows_logs_lambda',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_logs_batch'),
                rel='workflows_logs_batch',
                type='application/json',
            ),
        ]


class WorkflowTaskLogs(Records[str, dict[str, Any]], records_alias='logs'):
    pass
