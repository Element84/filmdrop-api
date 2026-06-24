from pydantic import BaseModel, Field

from .tasks import Task
from .util import DictRootModel


class WorkflowDefinition(BaseModel):
    id: str
    # TODO: we don't need the ARN to lookup the defn with cirrus
    #   Do we want it? Do we need a version field to detect changes?
    arn: str
    name: str = Field(default_factory=lambda data: data['id'])
    description: str | None = None
    steps_tasks: dict[str, Task] = Field(default_factory=dict)


class WorkflowDefinitions(DictRootModel[str, WorkflowDefinition], key_field='id'):
    pass
