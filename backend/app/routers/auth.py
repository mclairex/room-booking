from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services.auth import EmailAlreadyRegisteredError, register_user


router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post(
    "/register",
    summary="Cadastrar usuário",
    description=(
        "Cadastra um usuário com nome, e-mail e senha. "
        "O papel atribuído é sempre user. "
        "A senha e seu hash não são incluídos na resposta."
    ),
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {
            "description": "Usuário cadastrado com sucesso.",
        },
        409: {
            "description": "O e-mail informado já está cadastrado.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "Esse e-mail já foi cadastrado anteriormente. "
                            "Tente outro."
                        ),
                    },
                },
            },
        },
    },
)
def register(
    data: UserCreate,
    db: Session = Depends(get_db),
):
    try:
        return register_user(db, data)
    except EmailAlreadyRegisteredError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from None
