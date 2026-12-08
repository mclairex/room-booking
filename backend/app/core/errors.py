import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException


logger = logging.getLogger(__name__)


def validation_message(error: dict) -> str:
    kind = error["type"]
    context = error.get("ctx", {})
    if kind == "missing":
        return "Informe este campo."
    if kind == "extra_forbidden":
        return "Este campo não é permitido."
    if kind == "json_invalid":
        return "O corpo da requisição deve conter um JSON válido."
    if error.get("loc", [None])[-1] == "email":
        return "Informe um e-mail válido."
    if kind in {"string_type", "string_unicode"}:
        return "Informe um texto válido."
    if kind == "string_too_short":
        return f"Use pelo menos {context['min_length']} caracteres."
    if kind == "string_too_long":
        return f"Use no máximo {context['max_length']} caracteres."
    if kind in {"int_type", "int_parsing", "int_from_float"}:
        return "Informe um número inteiro."
    limits = {
        "greater_than": ("maior que", "gt"),
        "greater_than_equal": ("maior ou igual a", "ge"),
        "less_than": ("menor que", "lt"),
        "less_than_equal": ("menor ou igual a", "le"),
    }
    if kind in limits:
        comparison, key = limits[kind]
        return f"Informe um valor {comparison} {context[key]}."
    if kind == "value_error":
        return error["msg"].removeprefix("Value error, ")
    if kind.startswith(("reservation_", "availability_")):
        return error["msg"]
    return "O valor informado é inválido."


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        # Nunca ecoar input/ctx: podem conter senha, tokens ou o corpo inteiro.
        issues = [
            {"loc": list(item["loc"]), "msg": validation_message(item), "type": item["type"]}
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": issues})

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException) -> JSONResponse:
        message = error.detail
        if error.status_code == 404 and message == "Not Found":
            message = "Recurso não encontrado."
        elif error.status_code == 405 and message == "Method Not Allowed":
            message = "Método não permitido."
        return JSONResponse(status_code=error.status_code, content={"detail": message}, headers=error.headers)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
        logger.error("Falha de persistência: %s", type(error).__name__)
        if isinstance(error, OperationalError):
            return JSONResponse(
                status_code=503, content={"detail": "Serviço temporariamente indisponível. Tente novamente."}
            )
        return JSONResponse(status_code=500, content={"detail": "Não foi possível concluir a operação."})

    @app.middleware("http")
    async def unexpected_error(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as error:
            # Contém a falha antes de o servidor registrar sua mensagem/traceback.
            logger.error("Falha inesperada: %s", type(error).__name__)
            return JSONResponse(status_code=500, content={"detail": "Não foi possível concluir a operação."})
