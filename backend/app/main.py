from fastapi import FastAPI

from app.core.errors import register_error_handlers
from app.schemas.error import ErrorResponse, ValidationErrorResponse
from app.routers.auth import router as auth_router
from app.routers.room import router as room_router
from app.routers.reservation import router as reservation_router
from app.routers.user import router as user_router


app = FastAPI(
    title="Sala Livre",
    version="0.1.0",
    responses={
        422: {"model": ValidationErrorResponse, "description": "Dados de entrada inválidos."},
        500: {"model": ErrorResponse, "description": "Falha interna sem exposição de detalhes."},
        503: {"model": ErrorResponse, "description": "Serviço temporariamente indisponível."},
    },
)
register_error_handlers(app)

app.include_router(auth_router)
app.include_router(room_router)
app.include_router(reservation_router)
app.include_router(user_router)

@app.get("/")
def root():
    return {"message": "Sala Livre API is running"}
