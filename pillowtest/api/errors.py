"""One error shape for every failure: {"error": {"code", "message"}}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from pillowtest.core.errors import PillowTestError


class TooLarge(PillowTestError):
    code = "too_large"
    status = 413


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def _domain(_: Request, exc: PillowTestError) -> JSONResponse:
    return error_response(exc.status, exc.code, str(exc))


def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Name the bad fields only; do not echo submitted values back.
    fields = sorted({".".join(str(p) for p in e["loc"]) for e in exc.errors()})
    return error_response(422, "invalid_input", "Invalid or missing: " + ", ".join(fields))


def _http(_: Request, exc: HTTPException) -> JSONResponse:
    return error_response(exc.status_code, "http_error", str(exc.detail))


def install(app: FastAPI) -> None:
    app.add_exception_handler(PillowTestError, _domain)
    app.add_exception_handler(RequestValidationError, _validation)
    app.add_exception_handler(HTTPException, _http)
