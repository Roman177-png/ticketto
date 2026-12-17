from apps.common.exceptions import ValidationError


def resolve_ordering(*, value: str | None, allowed: tuple[str, ...], default: str) -> str:
    if value is None:
        return default
    field = value.lstrip("-")
    if field not in allowed:
        raise ValidationError(f"Cannot order by {field!r}.")
    return value
