from enum import Enum
from typing import Any, Optional
from fastapi.responses import JSONResponse


class ErrorCode(str, Enum):
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    UNSUPPORTED_FILE_TYPE = "UNSUPPORTED_FILE_TYPE"
    FILE_PARSE_FAILED = "FILE_PARSE_FAILED"
    NO_TEXT_LAYER = "NO_TEXT_LAYER"
    DOCUMENT_TOO_SHORT = "DOCUMENT_TOO_SHORT"
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    AUDIT_IN_PROGRESS = "AUDIT_IN_PROGRESS"
    AUDIT_FAILED = "AUDIT_FAILED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    INVALID_JURISDICTION = "INVALID_JURISDICTION"
    INVALID_DOCUMENT_TYPE = "INVALID_DOCUMENT_TYPE"
    EMBEDDING_FAILED = "EMBEDDING_FAILED"
    EXPORT_FAILED = "EXPORT_FAILED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AppError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        details: Optional[dict[str, Any]] = None,
        status_code: int = 400,
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        self.status_code = status_code
        super().__init__(self.message)


def error_response(error: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={
            "error": {
                "code": error.code.value,
                "message": error.message,
                "details": error.details,
            }
        },
    )
