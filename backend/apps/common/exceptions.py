class DomainError(Exception):
    status_code = 400
    title = "Domain error"
    code = "domain_error"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.title
        super().__init__(self.detail)


class NotFoundError(DomainError):
    status_code = 404
    title = "Resource not found"
    code = "not_found"


class ValidationError(DomainError):
    status_code = 400
    title = "Validation failed"
    code = "validation_error"


class ConflictError(DomainError):
    status_code = 409
    title = "Conflict"
    code = "conflict"


class PermissionDeniedError(DomainError):
    status_code = 403
    title = "Permission denied"
    code = "permission_denied"


class SeatUnavailableError(ConflictError):
    title = "Seat unavailable"
    code = "seat_unavailable"


class MaxTicketsExceededError(ConflictError):
    title = "Ticket limit exceeded"
    code = "max_tickets_exceeded"


class TicketsUnavailableError(ConflictError):
    title = "Tickets unavailable"
    code = "tickets_unavailable"
