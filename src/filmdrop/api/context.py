from contextvars import ContextVar

from fastapi import Request, Response

request_context: ContextVar[Request] = ContextVar('request_context')


async def set_request_context(request: Request, call_next) -> Response:
    with request_context.set(request):
        return await call_next(request)
