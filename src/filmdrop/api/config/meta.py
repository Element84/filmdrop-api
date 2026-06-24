from typing import Literal

from pydantic import BaseModel


class Meta(BaseModel):
    config_version: Literal[0]
    aws_region: str | None = None
