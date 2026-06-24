import abc
import asyncio

from functools import cached_property
from typing import Any

from cirrus.management.deployment import Deployment
from pydantic import BaseModel, Field, computed_field, model_validator

from .link import Link
from .records import Records, RecordsPage


class WorkflowTaskLogsLandingPage(BaseModel):
    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            Link(
                href=lambda request: request.url_for('get_workflows_logs_lambda'),
                rel='workflows_logs_lambda',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_logs_batch'),
                rel='workflows_logs_batch',
                type='application/json',
            ),
        ]


class WorkflowTaskLogs(Records[str, dict[str, Any]], records_alias='logs'):
    pass


class CirrusLogs(BaseModel):
    logs: list[dict[str, Any]]
    next_token: str | None = Field(None, validation_alias='nextToken')


class BaseTaskLogParams(BaseModel, abc.ABC):
    log_group_name: str
    limit: int = Field(100, exclude=True)
    pagination_token: str | None = Field(None, exclude=True)

    @model_validator(mode='before')
    @classmethod
    def base_log_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        if 'LogGroup' in data:
            data['log_group_name'] = data.pop('LogGroup')
        if 'pagination_token' in data and data['pagination_token'] is None:
            del data['pagination_token']

        return data

    async def get_logs(self, cirrus_deployment: Deployment) -> WorkflowTaskLogs:
        cirrus_logs = CirrusLogs.model_validate(
            (await self._get_logs(cirrus_deployment)),
        )
        return WorkflowTaskLogs(
            _page=RecordsPage(
                records=cirrus_logs.logs,
                limit=self.limit,
                pagination_token=cirrus_logs.next_token,
            ),
        )

    @abc.abstractmethod
    async def _get_logs(self, cirrus_deployment: Deployment) -> dict[str, Any]:
        raise NotImplementedError


class LambdaTaskLogParams(BaseTaskLogParams, extra='forbid'):
    lambda_request_id: str
    start_time: int
    end_time: int

    @model_validator(mode='before')
    @classmethod
    def lambda_log_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if 'lambdaRequestId' in data:
            data['lambda_request_id'] = data.pop('lambdaRequestId')
        if 'StartTimeUnixMs' in data:
            data['start_time'] = data.pop('StartTimeUnixMs')
        if 'EndTimeUnixMs' in data:
            data['end_time'] = data.pop('EndTimeUnixMs')

        return data

    async def _get_logs(self, cirrus_deployment: Deployment) -> dict[str, Any]:
        return await asyncio.to_thread(
            cirrus_deployment.get_lambda_logs,
            log_group_name=self.log_group_name,
            request_id=self.lambda_request_id,
            start_time=self.start_time,
            end_time=self.end_time,
            limit=self.limit,
            next_token=self.pagination_token,
        )


class BatchTaskLogParams(BaseTaskLogParams, extra='forbid'):
    log_stream_name: str

    @model_validator(mode='before')
    @classmethod
    def batch_log_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if 'logStreamName' in data:
            data['log_stream_name'] = data.pop('logStreamName')

        return data

    async def _get_logs(self, cirrus_deployment: Deployment) -> dict[str, Any]:
        return await asyncio.to_thread(
            cirrus_deployment.get_batch_logs,
            log_stream_name=self.log_stream_name,
            log_group_name=self.log_group_name,
            limit=self.limit,
            next_token=self.pagination_token,
        )
