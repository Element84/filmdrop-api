import pytest

from pydantic import TypeAdapter, ValidationError

from filmdrop.api.config.collections import (
    BaseCollectionMatcher,
    CatchAllCollectionMatcher,
    CollectionMatcher,
    Collections,
    JSONPathCollectionMatcher,
)

from .config import COLLECTIONS


def test_collections() -> None:
    collections = Collections.model_validate(COLLECTIONS)
    assert collections.keys() == {'collection-1', 'collection-2'}
    assert collections['collection-1'].id == 'collection-1'
    assert collections['collection-2'].id == 'number-2'


def test_collection_matcher_catch_all() -> None:
    matcher_dict = {
        'collection': 'collection-1',
        'type': 'catch_all',
    }
    collections = Collections.model_validate(COLLECTIONS)
    matcher: BaseCollectionMatcher = TypeAdapter(
        CollectionMatcher,
    ).validate_python(matcher_dict, context={'collections': collections})
    assert isinstance(matcher, CatchAllCollectionMatcher)


def test_collection_matcher_jsonpath() -> None:
    matcher_dict = {
        'collection': 'collection-1',
        'type': 'jsonpath',
        'pattern': '1234',
    }
    collections = Collections.model_validate(COLLECTIONS)
    matcher: BaseCollectionMatcher = TypeAdapter(
        CollectionMatcher,
    ).validate_python(matcher_dict, context={'collections': collections})
    assert isinstance(matcher, JSONPathCollectionMatcher)


def test_collection_matcher_jsonpath_bad_pattern() -> None:
    matcher_dict = {
        'collection': 'collection-1',
        'type': 'jsonpath',
        'pattern': '`1234`',
    }
    collections = Collections.model_validate(COLLECTIONS)
    with pytest.raises(ValidationError, match='Invalid jsonpath string: `1234`'):
        TypeAdapter(
            CollectionMatcher,
        ).validate_python(matcher_dict, context={'collections': collections})
