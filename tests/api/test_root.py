from httpx import Response

from filmdrop.api import __version__


def test_get_landing_page(test_client) -> None:
    response: Response = test_client.get('/')
    assert response.status_code == 200
    assert response.json() == {
        'title': 'Processing API',
        'description': 'API for data processing',
        'links': [
            {
                'href': 'http://testserver/',
                'rel': 'root',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/',
                'rel': 'self',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/openapi.json',
                'rel': 'service-desc',
                'type': 'application/json',
                'title': 'API definition for this endpoint as JSON',
            },
            {
                'href': 'http://testserver/docs',
                'rel': 'service-doc',
                'type': 'text/html',
                'title': 'API definition for this endpoint as HTML',
            },
            {
                'href': 'http://testserver/health',
                'rel': 'status',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/version',
                'rel': 'version',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows',
                'rel': 'workflows',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows/instances',
                'rel': 'workflows_instances',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows/runs',
                'rel': 'workflows_runs',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows/metrics',
                'rel': 'workflows_metrics',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows/sources',
                'rel': 'workflows_sources',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/storage',
                'rel': 'storage',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/collections',
                'rel': 'collections',
                'type': 'application/json',
            },
        ],
    }


def test_get_version(test_client) -> None:
    response: Response = test_client.get('/version')
    assert response.status_code == 200
    rjson = response.json()
    assert rjson == {
        'version': __version__,
        'links': [
            {
                'href': 'http://testserver/',
                'rel': 'root',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/version',
                'rel': 'self',
                'type': 'application/json',
            },
        ],
    }


def test_get_health(test_client) -> None:
    response: Response = test_client.get('/health')
    assert response.status_code == 200
    rjson = response.json()
    assert rjson['status'] == 'healthy'
