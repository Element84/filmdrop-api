from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Self

import boto3

from cirrus.lib.events import WorkflowMetricReader
from cirrus.management.deployment import Deployment as CirrusDeployment
from fastapi import FastAPI

from .config import APIConfig
from .config.deployments import Deployment as DeploymentConfig
from .models.index import DeploymentIndex
from .settings import Settings


@dataclass
class FilmdropDeployment:
    cirrus: CirrusDeployment
    index: DeploymentIndex
    metric_reader: WorkflowMetricReader

    @classmethod
    def from_deployment_config(
        cls,
        deployment: DeploymentConfig,
        session: boto3.Session,
    ) -> Self:
        cirrus = CirrusDeployment.from_name(deployment.id, session)

        # TODO: update cirrus-geo CF and filmdrop TF to add
        #       CIRRUS_WORKFLOW_METRIC_NAMESPACE to the environment.
        metric_reader = WorkflowMetricReader(
            metric_namespace=cirrus.environment['CIRRUS_PREFIX'] + 'workflow',
        )

        return cls(
            cirrus=cirrus,
            index=DeploymentIndex.from_deployment_config(deployment, cirrus, session),
            metric_reader=metric_reader,
        )


class RequestState(Mapping):
    def __init__(self, app: FastAPI, settings: Settings) -> None:
        self.app = app
        self.settings = settings
        config = APIConfig.from_setting(settings.config_file)

        if len(config.deployments) > 1:
            # FUTURE: how do we plan to support this? What does the API look like?
            raise ValueError(
                'Multiple FilmDrop deployments are not currently supported, got '
                f'{len(config.deployments)}',
            )

        if len(config.deployments) < 1:
            raise ValueError('A FilmDrop deployment configuration is required')

        self.boto3_session = boto3.Session(region_name=config.meta.aws_region)
        self.deployment = FilmdropDeployment.from_deployment_config(
            next(iter(config.deployments.values())),
            self.boto3_session,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        pass

    def __getitem__(self, key) -> Any:
        return self.__dict__[key]

    def __iter__(self) -> Iterator[str]:
        return self.__dict__.__iter__()

    def __len__(self) -> int:
        return len(self.__dict__)
