"""Custom exception classes for the Dynamic Table API."""


class InvalidArgumentsError(Exception):
    """Raised when request arguments fail validation.

    Attributes:
        message: A human-readable error description.
    """

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)
