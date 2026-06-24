from pydantic import Field

from .base_config import BaseConfig
from .deployments import Deployments
from .meta import Meta


class APIConfig(BaseConfig, extra='forbid'):
    deployments: Deployments = Field(
        default_factory=lambda: Deployments.model_validate({}),
    )
    meta: Meta
