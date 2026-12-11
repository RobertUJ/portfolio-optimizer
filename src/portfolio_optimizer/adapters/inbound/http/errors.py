"""Maps exceptions to HTTP responses in one place, so routes never need try/except."""

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from portfolio_optimizer.adapters.inbound.http.schemas import ErrorDetail, ErrorResponse
from portfolio_optimizer.adapters.inbound.http.ui import render_error
from portfolio_optimizer.adapters.inbound.http.uploads import FileTooLarge
from portfolio_optimizer.domain.errors import DomainError, OptimizationFailed


def error_response(request: Request, status_code: int, code: str, message: str) -> Response:
    if request.url.path.startswith("/ui/"):
        return render_error(request, status_code, message)
    body = ErrorResponse(error=ErrorDetail(code=code, message=message))
    return JSONResponse(body.model_dump(), status_code=status_code)


async def _domain_error(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, DomainError)
    return error_response(request, 422, exc.code, str(exc))


async def _optimization_failed(request: Request, exc: Exception) -> Response:
    return error_response(request, 500, OptimizationFailed.code, str(exc))


async def _file_too_large(request: Request, exc: Exception) -> Response:
    return error_response(request, 413, "FILE_TOO_LARGE", str(exc))


async def _invalid_request(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, RequestValidationError)
    problems = "; ".join(
        f"{'.'.join(str(part) for part in error['loc'][1:])}: {error['msg']}"
        for error in exc.errors()
    )
    return error_response(request, 422, "INVALID_REQUEST", problems or "invalid request")


async def _http_error(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, StarletteHTTPException)
    return error_response(request, exc.status_code, "HTTP_ERROR", str(exc.detail))


async def _unexpected(request: Request, exc: Exception) -> Response:
    # The traceback still reaches the logs; the client gets the usual shape without internals.
    return error_response(request, 500, "INTERNAL_ERROR", "unexpected error, please try again")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(OptimizationFailed, _optimization_failed)
    app.add_exception_handler(FileTooLarge, _file_too_large)
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected)
