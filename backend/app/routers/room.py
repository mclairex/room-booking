from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.db.session import get_db
from app.models.room import Room
from app.schemas.room import RoomCreate, RoomResponse
from app.services.room import create_room


router = APIRouter(prefix="/rooms", tags=["Salas"])


@router.post(
    "",
    summary="Cadastrar sala",
    description=(
        "Cadastra uma sala inicialmente ativa. Acesso exclusivo de administradores. "
        "Informe nome, capacidade inteira positiva e localização. "
        "O número é opcional, preserva zeros à esquerda e não precisa ser único. "
        "O campo is_active não é aceito na entrada."
    ),
    response_model=RoomResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "Sala cadastrada com sucesso."},
        401: {
            "description": "Credenciais de autenticação ausentes ou inválidas.",
            "content": {
                "application/json": {
                    "example": {"detail": "Não foi possível validar as credenciais."},
                },
            },
        },
        403: {
            "description": "Usuário autenticado sem permissão administrativa.",
            "content": {
                "application/json": {
                    "example": {"detail": "Acesso restrito a administradores."},
                },
            },
        },
    },
)
def register_room(data: RoomCreate, db: Session = Depends(get_db)) -> Room:
    return create_room(db, data)
