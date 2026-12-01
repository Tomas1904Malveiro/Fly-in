class ParseError(Exception):
    """Error found while parsing a map file."""

    def __init__(self, message: str, line_number: int | None = None) -> None:
        """Create a parse error.

        Args:
            message: Description of the cause.
            line_number: Line where the error happened, if known.
        """
        self.message = message
        self.line_number = line_number
        if line_number is None:
            super().__init__(message)
        else:
            super().__init__(f"line {line_number}: {message}")
