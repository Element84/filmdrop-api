from typing import Annotated, Literal

from jsonpath_ng import parse
from pydantic import AfterValidator, BaseModel, BeforeValidator, Field, HttpUrl

from .util import DictRootModel, ReferenceContextField


def validate_jsonpath_expr(expr: str) -> str:
    try:
        # we parse just to validate, we don't keep the
        # result because we don't need to use JSONPath
        # anywhere in this application
        parse(expr)
    except Exception as e:
        raise ValueError(f'Invalid jsonpath string: {expr}') from e

    # again, we return the input string, if it is valid,
    # because we want a string for our use-case here
    return expr


type JSONPathExpression = Annotated[str, AfterValidator(validate_jsonpath_expr)]


# base class here allows us to use this class as a base
# for derived models where we want to hide the href
class BaseCollection(BaseModel):
    id: str
    bucket: str


class Collection(BaseCollection):
    # TODO: a static href here might not be the way,
    #       or if it is then we need to fix the hrefs
    #       in the config to point to the proxy, right?
    href: HttpUrl


class Collections(DictRootModel[str, Collection], key_field='id'):
    pass


collection_resolver = ReferenceContextField('collections', Collections).resolve


# the generic here is to accommodate subclassing of the
# base class, used in the API to add links to the collection
class BaseCollectionMatcher[T: BaseCollection](BaseModel):
    collection: Annotated[T, BeforeValidator(collection_resolver)]


class CatchAllCollectionMatcher[T: BaseCollection](BaseCollectionMatcher[T]):
    type: Literal['catch_all']


class JSONPathCollectionMatcher[T: BaseCollection](BaseCollectionMatcher[T]):
    type: Literal['jsonpath']
    pattern: JSONPathExpression


type CollectionMatcher[T: BaseCollection] = Annotated[
    CatchAllCollectionMatcher[T] | JSONPathCollectionMatcher[T],
    Field(discriminator='type'),
]
