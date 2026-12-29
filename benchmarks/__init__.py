from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable

F = TypeVar("F", bound="Callable[..., Any]")


class _Decorator(Protocol):
    def __call__(self, /, func: F) -> F: ...


def add_attributes(**attrs: object) -> _Decorator:
    def decorator(func: F) -> F:
        for name, value in attrs.items():
            setattr(func, name, value)
        return func

    return decorator
