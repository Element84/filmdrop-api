import pytest

from pydantic import ValidationError

from filmdrop.api.config.tasks import LambdaImageTask, Tasks
from filmdrop.api.config.workflow_definitions import WorkflowDefinitions

from .config import TASKS, WORKFLOW_DEFINITIONS


def test_workflow_definitions() -> None:
    tasks = Tasks.model_validate(TASKS)
    defns = WorkflowDefinitions.model_validate(
        WORKFLOW_DEFINITIONS,
        context={'tasks': tasks},
    )
    assert defns.keys() == {'raw-to-l0', 'l0-to-l1'}
    assert defns['raw-to-l0'].name == 'raw-to-l0'
    assert isinstance(
        defns['raw-to-l0'].steps_tasks['raw-to-l0'],
        LambdaImageTask,
    )


def test_workflow_definitions_no_tasks() -> None:
    match = "Unable to resolve reference 'lambda-image-task': context not provided"
    with pytest.raises(ValidationError, match=match):
        WorkflowDefinitions.model_validate(WORKFLOW_DEFINITIONS)


def test_workflow_definitions_different_tasks() -> None:
    task_config = {}
    for k, v in TASKS.copy().items():
        task_config[k + '2'] = v

    tasks = Tasks.model_validate(task_config)

    match = "Unknown reference 'lambda-image-task'; known values: "
    with pytest.raises(ValidationError, match=match):
        WorkflowDefinitions.model_validate(
            WORKFLOW_DEFINITIONS,
            context={'tasks': tasks},
        )
