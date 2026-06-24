from __future__ import annotations

from collections.abc import (
    ItemsView,
    Iterator,
    KeysView,
    ValuesView,
)
from dataclasses import dataclass
from typing import Any

from pydantic import RootModel, ValidationInfo, model_validator


@dataclass
class ReferenceContextField:
    key: str
    type: type[DictRootModel]

    def resolve(
        self,
        data: Any,
        info: ValidationInfo,
    ) -> Any:
        if not isinstance(data, str):
            return data

        context = info.context.get(self.key) if isinstance(info.context, dict) else None

        if context is None:
            raise ValueError(
                f"Unable to resolve reference '{data}': "
                'context not provided. Hint: use `model_validate(..., '
                f"context={{'{self.key}': {self.type}}})`",
            )

        if not isinstance(context, self.type):
            raise ValueError(
                f"Unable to resolve reference '{data}': "
                'provided context should be type '
                f"'{self.type}', got '{type(context)}'",
            )

        try:
            data = context[data]
        except KeyError as e:
            raise ValueError(
                f"Unknown reference '{data}'; known values: {list(context)}",
            ) from e

        return data


class DictRootModel[A, B](RootModel[dict[A, B]]):
    _key_field: A | None = None

    def __init_subclass__(cls, key_field: A | None = None, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        cls._key_field = key_field

    @model_validator(mode='before')
    @classmethod
    def inject_key(cls, data: Any) -> Any:
        if cls._key_field is None:
            return data

        if not isinstance(data, dict):
            return data

        for key, val in data.items():
            if not isinstance(val, dict):
                return data

            # if inner value dict does not have a key of `_key_field`
            # then we want to use the source key as the value for that key
            val.setdefault(cls._key_field, key)

        return data

    def get(self, key: A, default: B | None = None) -> B | None:
        return self.root.get(key, default)

    def __getitem__(self, key: A) -> B:
        return self.root[key]

    def __len__(self) -> int:
        return len(self.root)

    # not sure why the BaseModel __iter__ has anything to
    # do with the type here, ignoring error for now
    def __iter__(self) -> Iterator[A]:  # type: ignore
        yield from self.root

    def __contains__(self, key: A) -> bool:
        return key in self.root

    def keys(self) -> KeysView[A]:
        return self.root.keys()

    def values(self) -> ValuesView[B]:
        return self.root.values()

    def items(self) -> ItemsView[A, B]:
        return self.root.items()
