from functools import cached_property
from typing import Self

from pydantic import computed_field

from filmdrop.api.config.sources import (
    S3Trigger,
    SNSTrigger,
)
from filmdrop.api.config.sources import Source as ConfigSource

from .link import Link
from .records import Records

__all__ = [
    'S3Trigger',
    'SNSTrigger',
    'Source',
    'Sources',
]


class Source(ConfigSource):
    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        links = [
            Link.root_link(),
            Link.self_link(
                lambda request: request.url_for(
                    'get_workflows_source',
                    source_id=self.id,
                ),
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_instances',
                ).include_query_params(
                    source_id=self.id,
                ),
                rel='workflows_instances',
                type='application/json',
            ),
        ]

        trigger = self.trigger
        if isinstance(trigger, S3Trigger):
            links.append(
                Link(
                    href=lambda request: request.url_for(
                        'get_storage_bucket',
                        bucket_name=trigger.bucket,
                    ),
                    rel='bucket',
                    type='application/json',
                ),
            )

        return links

    @classmethod
    def from_config_model(cls, model: ConfigSource) -> Self:
        return cls(**model.__dict__)


class Sources(Records[str, Source], records_alias='sources'):
    pass
