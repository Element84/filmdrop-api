from filmdrop.api.config.collections import Collections
from filmdrop.api.config.sources import Sources
from filmdrop.api.config.tasks import Tasks
from filmdrop.api.config.workflow_definitions import (
    WorkflowDefinitions,
)
from filmdrop.api.config.workflows import Workflows

from .config import (
    COLLECTIONS,
    SOURCES,
    TASKS,
    WORKFLOW_DEFINITIONS,
    WORKFLOWS,
)


def test_workflows() -> None:
    tasks = Tasks.model_validate(TASKS)
    defns = WorkflowDefinitions.model_validate(
        WORKFLOW_DEFINITIONS,
        context={'tasks': tasks},
    )
    collections = Collections.model_validate(COLLECTIONS)
    sources = Sources.model_validate(SOURCES)
    workflows = Workflows.model_validate(
        WORKFLOWS,
        context={
            'collections': collections,
            'sources': sources,
            'workflow_definitions': defns,
        },
    )
    assert workflows.keys() == {'raw-to-l0', 'l0-to-l1'}
