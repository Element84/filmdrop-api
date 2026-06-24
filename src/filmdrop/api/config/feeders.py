from typing import Annotated, Literal

from pydantic import BaseModel, Field


class BaseFeeder(BaseModel):
    id: str
    name: str = Field(default_factory=lambda data: data['id'])
    arn: str


class LambdaFeeder(BaseFeeder):
    type: Literal['lambda']


type Feeder = Annotated[
    LambdaFeeder,
    Field(discriminator='type'),
]
