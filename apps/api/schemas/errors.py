"""Stable error codes for HTTP API clients."""
from fastapi import HTTPException


class ApiError(HTTPException):
    def __init__(self, status_code: int, code: str, detail: str, context: dict[str, str] | None = None):
        super().__init__(status_code=status_code, detail=detail)
        self.code = code
        self.context = context


STATUS_CODES = {
    400: "invalid_request",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "invalid_request",
    502: "upstream_failure",
    503: "service_unavailable",
}
