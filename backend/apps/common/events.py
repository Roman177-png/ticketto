from collections import defaultdict
from collections.abc import Callable

_handlers: dict[type, list[Callable[[object], None]]] = defaultdict(list)


def register[T](event_type: type[T], handler: Callable[[T], None]) -> None:
    _handlers[event_type].append(handler)  # type: ignore[arg-type]


def dispatch(event: object) -> None:
    for handler in _handlers[type(event)]:
        handler(event)
