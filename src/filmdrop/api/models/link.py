import logging

from collections.abc import Callable
from typing import Annotated, Any, Self

from fastapi import Request
from pydantic import (
    AfterValidator,
    AnyUrl,
    BaseModel,
    Field,
    FieldSerializationInfo,
    Json,
    PlainSerializer,
    SerializerFunctionWrapHandler,
    WithJsonSchema,
    model_serializer,
)

from filmdrop.api.context import request_context

logger = logging.getLogger(__name__)

type UrlGenerator = Callable[[Request], object]


def gen_url(value: UrlGenerator | AnyUrl, info: FieldSerializationInfo) -> AnyUrl:
    if not callable(value):
        return value

    try:
        request = request_context.get(None)

        if not request:
            request = (
                info.context.get(
                    'request',
                )
                if isinstance(info.context, dict)
                else None
            )

        if not request:
            raise ValueError('No context available for URL generation')

        if not isinstance(request, Request):
            raise ValueError(
                f'Provided request is not type {Request}, got {type(request)}',
            )

        try:
            url = value(request)
        except Exception as e:
            raise ValueError('Link href url generator function failed') from e

        # pass it through this chain to validate
        # the value returned is actually a URL
        return is_url(url)
    except Exception:
        logger.exception('Failed gen_url call')
        raise


def is_url(value: object) -> AnyUrl:
    return value if isinstance(value, AnyUrl) else AnyUrl(str(value))


type Url = Annotated[
    Annotated[UrlGenerator, PlainSerializer(gen_url)]
    | Annotated[object, AfterValidator(is_url)],
    Field(union_mode='left_to_right'),
    WithJsonSchema(
        {'type': 'string', 'format': 'uri'},
    ),
]


class Link(BaseModel, extra='allow'):
    href: Url
    rel: str
    type: str | None = None
    title: str | None = None
    method: str | None = None
    headers: dict[str, str | list[str]] | None = None
    body: Json[Any] = None

    # overriding the default serialization to
    # filter None field values from dumped json
    # leave return type unspecified to prevent
    # modifying the type's jsonschema
    @model_serializer(mode='wrap', when_used='json')
    def serialize(self, handler: SerializerFunctionWrapHandler):  # type: ignore [no-untyped-def]
        serialized = handler(self)
        return {k: v for k, v in serialized.items() if v is not None}

    @classmethod
    def root_link(cls) -> Self:
        return cls(
            href=lambda request: request.url_for('get_landing_page'),
            rel='root',
            type='application/json',
        )

    @classmethod
    def self_link(cls, href: Url | None = None, **kwargs) -> Self:
        attrs = {
            'href': href
            if href
            else lambda request: request.url_for(
                'get_landing_page',
            ).replace(
                path=request.url.path,
                fragment=request.url.fragment,
                query=request.url.query,
            ),
            'rel': 'self',
            'type': 'application/json',
        }
        attrs.update(**kwargs)
        return cls.model_validate(attrs)

    @classmethod
    def next_link(cls, pagination_token: str, limit: int, **kwargs) -> Self:
        attrs = {
            'href': lambda request: request.url_for(
                'get_landing_page',
            )
            .replace(
                path=request.url.path,
                fragment=request.url.fragment,
                query=request.url.query,
            )
            .include_query_params(
                pagination_token=pagination_token,
                limit=limit,
            ),
            'rel': 'next',
            'type': 'application/json',
        }
        attrs.update(**kwargs)
        return cls.model_validate(attrs)
