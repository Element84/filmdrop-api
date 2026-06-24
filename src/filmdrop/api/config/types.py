import urllib.parse

from pathlib import Path
from typing import Annotated, Any

from pydantic import AnyUrl, PlainValidator

type _ConfigFileSetting = AnyUrl | Path


def validate_config_file_setting(value: Any) -> _ConfigFileSetting:
    url = urllib.parse.urlparse(str(value), scheme='file')
    if url.scheme == 'file':
        return Path(url.path).absolute()

    return AnyUrl(value)


type ConfigFileSetting = Annotated[
    _ConfigFileSetting,
    PlainValidator(validate_config_file_setting),
]
