from filmdrop.api.config.meta import Meta

from .config import META


def test_meta() -> None:
    meta = Meta.model_validate(META)
    assert meta.config_version == 0
