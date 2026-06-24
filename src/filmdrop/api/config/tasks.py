from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field
from pydantic_extra_types.s3 import S3Path

from .util import DictRootModel, ReferenceContextField


class Tasks(DictRootModel[str, 'Task'], key_field='id'):
    pass


task_resolver = ReferenceContextField('tasks', Tasks).resolve


class BaseTask(BaseModel):
    id: str
    name: str = Field(default_factory=lambda data: data['id'])


class BaseLambdaTask(BaseTask):
    type: Literal['lambda']
    arn: str


class LambdaZipTask(BaseLambdaTask):
    zip: S3Path


class LambdaImageTask(BaseLambdaTask):
    image: str


type LambdaTask = Annotated[
    LambdaZipTask | LambdaImageTask,
    Field(union_mode='left_to_right'),
]


class BatchTask(BaseTask):
    type: Literal['batch']
    arn: str
    image: str


type Task = Annotated[
    BatchTask | LambdaTask,
    Field(discriminator='type'),
    BeforeValidator(task_resolver),
]
