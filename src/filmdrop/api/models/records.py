import abc

from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from typing import Protocol, Unpack

from pydantic import BaseModel, ConfigDict, computed_field

from .link import Link


class HashableComparable(Hashable, Protocol):
    def __lt__[CT](self: CT, other: CT, /) -> bool: ...


@dataclass
class RecordsPage[K: HashableComparable, I]:
    records: Sequence[I]
    pagination_token: K | None
    limit: int


class Records[K: HashableComparable, I](
    BaseModel,
    abc.ABC,
):
    _page: RecordsPage[K, I]

    # Weirdness abounds here!
    #
    # Pydantic and typecheckers cannot agree when it comes to these private
    # attrs. If we use just PrivateAttr then it isn't added to the __init__
    # signature.  And if we override __init__ then type checkers flag
    # constructor calls to say the class does not.  have the given parameter.
    # If we don't use PrivateAttr and don't override __init__ then at runtime
    # __init__ doesn't have the parameter defined (because __init__ is
    # generated at runtime by pydantic), but type checkers don't complain! So
    # we have to do both: don't use PrivateAttr and do override __init__.
    #
    # Sigh.
    def __init__(self, _page: RecordsPage[K, I], **kwargs) -> None:
        super().__init__(**kwargs)
        self._page = _page

    def __init_subclass__(
        cls,
        *,
        records_alias: str | None = None,
        **kwargs: Unpack[ConfigDict],
    ) -> None:
        super().__init_subclass__(**kwargs)
        cls.model_computed_fields['records'].alias = records_alias

    # Records instances are not reused, so let's sidestep
    # potential future confusion by not using caching here.
    @computed_field
    @property
    def records(self) -> Sequence[I]:
        return self._page.records

    @computed_field
    @property
    def record_count(self) -> int:
        return len(self._page.records)

    @computed_field()
    @property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            *(
                [
                    Link.next_link(
                        str(self._page.pagination_token),
                        self._page.limit,
                    ),
                ]
                if self._page.pagination_token
                else []
            ),
            *self.add_links(),
        ]

    def add_links(self) -> Sequence[Link]:
        return ()
