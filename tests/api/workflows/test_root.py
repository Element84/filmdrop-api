from httpx import Response


def test_get_workflows_landing_page(test_client) -> None:
    response: Response = test_client.get('/workflows')
    assert response.status_code == 200
    assert response.json() == {
        'links': [
            {
                'href': 'http://testserver/',
                'rel': 'root',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows',
                'rel': 'self',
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
                'href': 'http://testserver/workflows/definitions',
                'rel': 'workflows_definitions',
                'type': 'application/json',
            },
            {
                'href': 'http://testserver/workflows/logs',
                'rel': 'workflows_logs',
                'type': 'application/json',
            },
        ],
    }
