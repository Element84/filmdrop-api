from datetime import UTC, datetime, timedelta
from functools import cached_property, lru_cache
from typing import Self

import boto3

from cirrus.lib.utils import get_client
from fastapi import Request
from pydantic import BaseModel, computed_field

from filmdrop.api.context import request_context
from filmdrop.api.exceptions import NotFoundError

from .link import Link
from .records import Records


class StorageLandingPage(BaseModel):
    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            Link(
                href=lambda request: request.url_for('get_storage_buckets'),
                rel='buckets',
                type='application/json',
            ),
        ]


@lru_cache(maxsize=1024)
def _compute_bucket_size(bucket_name: str, ttl: str) -> int | None:
    request: Request | None = request_context.get(None)
    if request is None:
        return None

    cw = get_client('cloudwatch', session=request.state.boto3_session)
    # TODO: Consider if we can find a way to get this list dynamically
    storage_dims = [
        'DeepArchiveObjectOverhead',
        'DeepArchiveS3ObjectOverhead',
        'DeepArchiveStagingStorage',
        'DeepArchiveStorage',
        'ExpressOneZoneStorage',
        'GlacierInstantRetrievalStorage',
        'GlacierIRSizeOverhead',
        'GlacierObjectOverhead',
        'GlacierS3ObjectOverhead',
        'GlacierStagingStorage',
        'GlacierStorage',
        'IntAAObjectOverhead',
        'IntAAS3ObjectOverhead',
        'IntDAAObjectOverhead',
        'IntDAAS3ObjectOverhead',
        'IntelligentTieringAAStorage',
        'IntelligentTieringAIAStorage',
        'IntelligentTieringDAAStorage',
        'IntelligentTieringFAStorage',
        'IntelligentTieringIAStorage',
        'OneZoneIASizeOverhead',
        'OneZoneIAStorage',
        'ReducedRedundancyStorage',
        'StandardIASizeOverhead',
        'StandardIAStorage',
        'StandardStorage',
    ]
    mdqs = [
        {
            'Id': f'm{i}',
            'MetricStat': {
                'Metric': {
                    'Namespace': 'AWS/S3',
                    'MetricName': 'BucketSizeBytes',
                    'Dimensions': [
                        {
                            'Name': 'BucketName',
                            'Value': bucket_name,
                        },
                        {
                            'Name': 'StorageType',
                            'Value': storage_dim,
                        },
                    ],
                },
                'Period': 86400,
                'Stat': 'Maximum',
            },
            'ReturnData': True,
        }
        for i, storage_dim in enumerate(storage_dims)
    ] + [
        {
            'Id': 'total',
            'Expression': '+'.join(f'm{i}' for i in range(len(storage_dims))),
            'ReturnData': True,
        },
    ]

    now = datetime.now(UTC)
    cwresp = cw.get_metric_data(
        MetricDataQueries=mdqs,
        StartTime=now - timedelta(days=3),
        EndTime=now,
        ScanBy='TimestampDescending',
    )

    total_values = next(
        mdr for mdr in cwresp['MetricDataResults'] if mdr['Id'] == 'total'
    ).get('Values')

    return int(total_values[0]) if total_values else None


class Bucket(BaseModel):
    name: str
    region: str

    @classmethod
    def get_bucket(cls, bucket_name: str, session: boto3.Session) -> Self:
        s3resp = get_client('s3', session=session).head_bucket(Bucket=bucket_name)
        region = s3resp.get('BucketRegion', None)

        if not region:
            raise NotFoundError(f'Bucket not found: {bucket_name}')

        return cls(
            name=bucket_name,
            region=region,
        )

    @computed_field
    def total_size_bytes(self) -> int | None:
        ttl = datetime.now(UTC).strftime('%Y-%m-%dT%H:00:00Z')
        return _compute_bucket_size(self.name, ttl)

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(
                href=lambda request: request.url_for(
                    'get_storage_bucket',
                    bucket_name=self.name,
                ),
            ),
        ]


class Buckets(Records[str, Bucket], records_alias='buckets'):
    pass
