import pytest

from pydantic import TypeAdapter

from filmdrop.api.config.tasks import (
    BaseTask,
    BatchTask,
    LambdaImageTask,
    LambdaZipTask,
    Task,
    Tasks,
)

from .config import TASKS


def test_tasks() -> None:
    tasks = Tasks.model_validate(TASKS)
    assert tasks.keys() == {'lambda-image-task', 'lambda-zip-task', 'batch-task'}
    assert isinstance(tasks['lambda-image-task'], LambdaImageTask)
    assert isinstance(tasks['lambda-zip-task'], LambdaZipTask)
    assert isinstance(tasks['batch-task'], BatchTask)


def test_task_from_reference() -> None:
    tasks = Tasks.model_validate(TASKS)
    task: BaseTask = TypeAdapter(Task).validate_python(
        'lambda-zip-task',
        context={'tasks': tasks},
    )
    assert isinstance(task, LambdaZipTask)


def test_task_from_reference_no_context() -> None:
    name = 'lambda-zip-task'
    match = f"Unable to resolve reference '{name}': context not provided"
    with pytest.raises(ValueError, match=match):
        TypeAdapter(Task).validate_python(name)


def test_task_from_reference_bad() -> None:
    tasks = Tasks.model_validate(TASKS)
    name = 'not_found'
    match = (
        f"Unknown reference '{name}'; known values: "
        r"\['lambda-image-task', 'lambda-zip-task', 'batch-task'\]"
    )
    with pytest.raises(ValueError, match=match):
        TypeAdapter(Task).validate_python(name, context={'tasks': tasks})
