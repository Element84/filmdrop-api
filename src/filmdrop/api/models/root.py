from functools import cached_property
from typing import Literal, Self

from fastapi import Request
from pydantic import BaseModel, Field, computed_field

from filmdrop.api import __version__

from .link import Link


class RootLandingPage(BaseModel):
    title: str = ''
    description: str = ''

    @classmethod
    def from_request(cls, request: Request) -> Self:
        return cls(
            title=request.app.title,
            description=request.app.description,
        )

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            Link(
                href=lambda request: request.url_for('openapi'),
                rel='service-desc',
                type='application/json',
                title='API definition for this endpoint as JSON',
            ),
            Link(
                href=lambda request: request.url_for('swagger_ui_html'),
                rel='service-doc',
                type='text/html',
                title='API definition for this endpoint as HTML',
            ),
            Link(
                href=lambda request: request.url_for('get_health'),
                rel='status',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_version'),
                rel='version',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_landing_page'),
                rel='workflows',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_instances'),
                rel='workflows_instances',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_runs'),
                rel='workflows_runs',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for(
                    'get_workflows_metrics_aggregated',
                ),
                rel='workflows_metrics',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_workflows_sources'),
                rel='workflows_sources',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_storage_landing_page'),
                rel='storage',
                type='application/json',
            ),
            Link(
                href=lambda request: request.url_for('get_collections'),
                rel='collections',
                type='application/json',
            ),
        ]


class HealthStatus(BaseModel):
    status: Literal['healthy', 'unhealthy'] = 'healthy'


class VersionInfo(BaseModel):
    version: str = __version__
    links: list[Link] = Field(
        default_factory=lambda: [
            Link.root_link(),
            Link.self_link(),
        ],
    )
