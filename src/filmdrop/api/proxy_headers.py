from fastapi import Request, Response


def set_host_header(request: Request, host: str) -> None:
    headers = dict(request.scope.get('headers', {}))
    headers[b'host'] = host.encode()
    request.scope['headers'] = list(headers.items())


async def proxy_headers_middleware(request: Request, call_next) -> Response:
    if host := request.headers.get('X-Forwarded-Host'):
        set_host_header(request, host)
    if root_path := request.headers.get('X-Forwarded-Prefix'):
        request.scope['root_path'] = root_path

    return await call_next(request)
