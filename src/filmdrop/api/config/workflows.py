from functools import cached_property
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, Field

from .collections import CollectionMatcher
from .feeders import Feeder
from .sources import Source, Sources
from .util import DictRootModel, ReferenceContextField
from .workflow_definitions import WorkflowDefinition, WorkflowDefinitions

source_resolver = ReferenceContextField('sources', Sources).resolve
definition_resolver = ReferenceContextField(
    'workflow_definitions',
    WorkflowDefinitions,
).resolve


class WorkflowParameters(BaseModel):
    workflow: dict[str, Any] = Field(default_factory=dict)
    tasks: dict[str, dict[str, Any]] = Field(default_factory=dict)


class Workflow(BaseModel):
    name: str
    display_name: str = Field(default_factory=lambda data: data['name'])
    description: str | None = None
    source: Annotated[Source, BeforeValidator(source_resolver)]
    definition: Annotated[WorkflowDefinition, BeforeValidator(definition_resolver)]
    feeder: Feeder
    collection_matchers: list[CollectionMatcher]
    parameters: WorkflowParameters = Field(default_factory=WorkflowParameters)

    @cached_property
    def id(self) -> str:
        return f'{self.source.id}/workflow-{self.definition.id}'


class Workflows(DictRootModel[str, Workflow], key_field='name'):
    pass
