from typing import Self

from pydantic import Field, HttpUrl, computed_field

from filmdrop.api.config.collections import BaseCollection
from filmdrop.api.config.collections import Collection as ConfigCollection

from .link import Link
from .records import Records


class Collection(BaseCollection):
    href: HttpUrl = Field(exclude=True)

    @classmethod
    def from_config_model(cls, model: ConfigCollection) -> Self:
        return cls(
            id=model.id,
            bucket=model.bucket,
            href=model.href,
        )

    @computed_field
    @property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(
                lambda request: request.url_for(
                    'get_collection',
                    collection_id=self.id,
                ),
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_storage_bucket',
                    bucket_name=self.bucket,
                ),
                rel='bucket',
                type='application/json',
            ),
            Link(
                href=self.href,
                # TODO: better rel name
                rel='stac',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_instances',
                ).include_query_params(
                    collection_id=self.id,
                ),
                rel='workflows_instances',
                type='application/json',
            ),
        ]


class Collections(Records[str, Collection], records_alias='collections'):
    pass
