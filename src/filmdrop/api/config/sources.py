from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from .util import DictRootModel


class S3Trigger(BaseModel):
    type: Literal['s3']
    bucket: str
    filter: str


class SNSMessageType(StrEnum):
    STAC_ITEM = 'stac_item'


class SNSTrigger(BaseModel):
    type: Literal['sns']
    arn: str
    filter: dict[str, Any]
    message_type: SNSMessageType


type SourceTrigger = Annotated[
    S3Trigger | SNSTrigger,
    Field(discriminator='type'),
]


class Source(BaseModel):
    id: str
    name: str = Field(default_factory=lambda data: data['id'])
    description: str | None = None
    trigger: SourceTrigger


class Sources(DictRootModel[str, Source], key_field='id'):
    pass
