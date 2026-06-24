import json

from abc import ABC
from pathlib import Path
from typing import Any, Self, assert_never

from pydantic import AnyUrl, BaseModel

from .exceptions import ConfigError, ConfigParsingError
from .types import ConfigFileSetting


class BaseConfig(ABC, BaseModel, extra='forbid'):
    @classmethod
    def from_setting(cls, setting: ConfigFileSetting) -> Self:
        match setting:
            case Path():
                return cls.from_file(setting)
            case AnyUrl():
                return cls.from_url(setting)
            case _:
                assert_never(setting)

    @classmethod
    def from_file(cls, path: Path) -> Self:
        return cls.from_json(path.read_text())

    @classmethod
    def from_url(cls, url: AnyUrl) -> Self:
        match url.scheme:
            case 's3':
                return cls.from_json(cls.get_s3_object(url))
            case unknown:
                raise ValueError(
                    f"Config URL scheme currently unsupported: '{unknown}'",
                )

    @classmethod
    def from_json(cls, j: str) -> Self:
        try:
            decoded = json.loads(j)
        except Exception as e:
            raise ConfigParsingError('Failed to parse config') from e

        return cls.from_dict(decoded)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Self:
        try:
            return cls(**d)
        except Exception as e:
            raise ConfigParsingError('Failed to parse config') from e

    @staticmethod
    def get_s3_object(url: AnyUrl) -> str:
        import boto3

        bucket = url.host
        key = url.path.lstrip('/') if url.path else None

        if not bucket or not key:
            raise ValueError(
                'Invalid S3 URL. Should be like '
                f"'s3://bucket-name/object-key', got '{url}'",
            )

        s3 = boto3.client('s3')

        try:
            return s3.get_object(Bucket=bucket, Key=key)['Body'].read().decode()
        except Exception as e:
            raise ConfigError('Failed to download configuration file.') from e
