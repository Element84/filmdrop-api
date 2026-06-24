META = {
    'config_version': 0,
    'aws_region': 'us-testing-2',
}

SOURCES = {
    's3_source': {
        'name': 's3-ingest',
        'trigger': {
            'type': 's3',
            'bucket': 'a-bucket',
            'filter': '*',
        },
    },
    'sns_source': {
        'trigger': {
            'type': 'sns',
            'arn': 'arn:aws:sns:us-west-1:012345678901:a-topic-name',
            'filter': {
                'collection': [
                    'modis-aqua-l0',
                ],
            },
            'message_type': 'stac_item',
        },
    },
}

COLLECTIONS = {
    'collection-1': {
        'href': 'https://example.com/collections/collection-1',
        'bucket': 'bucket-c1',
    },
    'collection-2': {
        'id': 'number-2',
        'href': 'https://example.com/collections/number-2',
        'bucket': 'bucket-c2',
    },
}

TASKS = {
    'lambda-image-task': {
        'name': 'raw-to-l0-processor',
        'type': 'lambda',
        'arn': 'arn:aws:lambda:us-west-1:012345678901:function:raw-to-l0',
        'image': (
            '012345678901.dkr.ecr.us-west-1.amazonaws.com/'
            'raw-to-l0@sha256:'
            'cdc2db203e1aa5615def241669004f9d99e09681c70cb7ab7ad48dec03329fbe'
        ),
    },
    'lambda-zip-task': {
        'type': 'lambda',
        'arn': 'arn:aws:lambda:us-west-1:012345678901:function:zip-task',
        'zip': 's3://zip-bucket/dists/a-lambda.zip',
    },
    'batch-task': {
        'type': 'batch',
        'arn': ('arn:aws:batch:us-west-1:012345678901:job-definition/l0-to-l1:30'),
        'image': (
            '012345678901.dkr.ecr.us-west-1.amazonaws.com/'
            'l0-to-l1:latest@sha256:'
            '91addef4579a679d9c0b061758e1653580dc430fc638bf0e6b25f538c61ff146'
        ),
    },
}

WORKFLOW_DEFINITIONS = {
    'raw-to-l0': {
        'arn': 'arn:aws:states:eu-west-1:012345678901:stateMachine:raw-to-l0',
        'display_name': 'RAW to L0',
        'description': 'Converts raw files to the L0 files for the data products.',
        'steps_tasks': {
            'raw-to-l0': 'lambda-image-task',
        },
    },
    'l0-to-l1': {
        'name': 'l0-to-l1-definition',
        'arn': 'arn:aws:states:eu-west-1:012345678901:stateMachine:l0-to-l1',
        'display_name': 'L0 to L1',
        'description': (
            'Processes L0 files into the L1 data product, with a preview COG.'
        ),
        'steps_tasks': {
            'l0-to-l1': 'batch-task',
            'lambda-task': 'lambda-zip-task',
        },
    },
}

WORKFLOWS = {
    'raw-to-l0': {
        'display_name': 'RAW to L0',
        'description': 'Converts raw files to L0 products.',
        'source': 's3_source',
        'definition': 'raw-to-l0',
        'parameters': {
            'tasks': {
                'raw-to-l0': {
                    'raw_file_href': '{ triggered_href }',
                },
            },
        },
        'collection_matchers': [
            {
                'collection': 'collection-1',
                'type': 'catch_all',
            },
        ],
        'feeder': {
            'type': 'lambda',
            'id': 'feed-raw-to-l0',
            'arn': 'arn:aws:lambda:us-west-1:012345678901:function:feed-raw-to-l0',
        },
    },
    'l0-to-l1': {
        'display_name': 'L0 to L1',
        'description': 'Processes L0 files into L1 data products.',
        'source': 'sns_source',
        'definition': 'l0-to-l1',
        'collection_matchers': [
            {
                'collection': 'collection-2',
                'type': 'jsonpath',
                'pattern': '1234',
            },
        ],
        'feeder': {
            'type': 'lambda',
            'id': 'feed-l0-to-l1',
            'arn': 'arn:aws:lambda:us-west-1:012345678901:function:l0-to-l1',
        },
    },
}

DEPLOYMENTS = {
    'deployment_a': {
        'sources': SOURCES,
        'collections': COLLECTIONS,
        'tasks': TASKS,
        'workflow_definitions': WORKFLOW_DEFINITIONS,
        'workflows': WORKFLOWS,
    },
}

CONFIG = {
    'meta': META,
    'deployments': DEPLOYMENTS,
}
