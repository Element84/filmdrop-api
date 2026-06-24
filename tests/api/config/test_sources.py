from filmdrop.api.config.sources import Sources

from .config import SOURCES


def test_sources() -> None:
    sources = Sources.model_validate(SOURCES)
    assert sources.keys() == {'s3_source', 'sns_source'}
    assert sources['sns_source'].name == 'sns_source'
    assert sources['s3_source'].name == 's3-ingest'
