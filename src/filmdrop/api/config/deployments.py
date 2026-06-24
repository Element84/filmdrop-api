from typing import Any

from pydantic import BaseModel, model_validator

from filmdrop.api.config.util import DictRootModel

from .collections import Collections
from .sources import Sources
from .tasks import Tasks
from .workflow_definitions import WorkflowDefinitions
from .workflows import Workflows


class Deployment(BaseModel):
    id: str
    collections: Collections
    sources: Sources
    tasks: Tasks
    workflow_definitions: WorkflowDefinitions
    workflows: Workflows
    region: str | None = None

    @model_validator(mode='before')
    @classmethod
    def inject_metadata_references(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        # need to control context to resolve references
        new_data = data.copy()
        new_data['tasks'] = Tasks.model_validate(data.get('tasks', {}))
        new_data['collections'] = Collections.model_validate(
            data.get('collections', {}),
        )
        new_data['sources'] = Sources.model_validate(data.get('sources', {}))
        new_data['workflow_definitions'] = WorkflowDefinitions.model_validate(
            data.get('workflow_definitions', {}),
            context=new_data,
        )
        new_data['workflows'] = Workflows.model_validate(
            data.get('workflows', {}),
            context=new_data,
        )

        return new_data


class Deployments(DictRootModel[str, Deployment], key_field='id'):
    pass
