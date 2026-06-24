import itertools

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Self

import boto3

from cirrus.management.deployment import Deployment as CirrusDeployment

from filmdrop.api.config.deployments import Deployment as DeploymentConfig
from filmdrop.api.exceptions import DuplicateKeyError, NotFoundError

from .collections import Collection
from .records import HashableComparable, RecordsPage
from .sources import S3Trigger, Source
from .storage import Bucket
from .workflows import Workflow, WorkflowDefinition


@dataclass
class DeploymentIndex:
    class Index[K: HashableComparable, I]:
        def __init__(
            self,
            *items: I,
            index_key: Callable[[I], K],
        ) -> None:
            ordered = sorted(
                ((index_key(item), item) for item in items),
                key=lambda x: x[0],
            )

            self._items_index: dict[K, I] = {}

            keys: list[K] = []
            values: list[I] = []
            exceptions: list[Exception] = []
            for key, val in ordered:
                if key in self._items_index:
                    exceptions.append(DuplicateKeyError(key))
                    continue

                self._items_index[key] = val
                keys.append(key)
                values.append(val)

            self.keys = tuple(keys)
            self.values = tuple(values)
            self.value_to_key = index_key

            if exceptions:
                raise ExceptionGroup(
                    'Encountered errors building index',
                    exceptions,
                )

        def get_item(self, key: K) -> I:
            try:
                return self._items_index[key]
            except KeyError:
                raise NotFoundError(f'Unknown ID: {key}') from None

        def get_page(
            self,
            start_key: K | None,
            limit: int,
            predicate: Callable[[I], bool] | None = None,
        ) -> RecordsPage[K, I]:
            try:
                start = self.keys.index(start_key) if start_key else 0
            except ValueError:
                raise NotFoundError(f'Invalid token: {start_key}') from None

            records: Sequence[I]

            if predicate:
                matches = list(
                    itertools.islice(
                        filter(predicate, self.values[start:]),
                        limit + 1,
                    ),
                )
                records = matches[:limit]
                token = self.value_to_key(matches[-1]) if len(matches) > limit else None
            else:
                end = start + limit
                records = self.values[start:end]
                token = self.keys[end] if end > 0 and end < len(self.keys) else None

            return RecordsPage(
                records=records,
                pagination_token=token,
                limit=limit,
            )

    buckets: Index[str, Bucket]
    collections: Index[str, Collection]
    # TODO: tasks
    sources: Index[str, Source]
    workflows: Index[str, Workflow]
    workflow_definitions: Index[str, WorkflowDefinition]

    @classmethod
    def from_deployment_config(
        cls,
        deployment_config: DeploymentConfig,
        cirrus_deployment: CirrusDeployment,
        session: boto3.Session,
    ) -> Self:
        collections = [
            Collection.from_config_model(cc)
            for cc in deployment_config.collections.values()
        ]
        sources = [
            Source.from_config_model(cs) for cs in deployment_config.sources.values()
        ]
        workflows = [
            Workflow.from_config_model(cwf)
            for cwf in deployment_config.workflows.values()
        ]
        workflow_definitions = [
            WorkflowDefinition.from_config_model(cwfd, cirrus_deployment)
            for cwfd in deployment_config.workflow_definitions.values()
        ]
        buckets = [Bucket.get_bucket(col.bucket, session) for col in collections]
        buckets += [
            Bucket.get_bucket(source.trigger.bucket, session)
            for source in sources
            if isinstance(source.trigger, S3Trigger)
        ]
        return cls(
            buckets=cls.Index(*buckets, index_key=lambda x: x.name),
            collections=cls.Index(*collections, index_key=lambda x: x.id),
            sources=cls.Index(*sources, index_key=lambda x: x.id),
            workflows=cls.Index(*workflows, index_key=lambda x: x.id),
            workflow_definitions=cls.Index(
                *workflow_definitions,
                index_key=lambda x: x.id,
            ),
        )
