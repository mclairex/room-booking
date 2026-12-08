from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import TokenResponse, UserLogin
from app.schemas.user import UserCreate, UserResponse
from app.services.auth import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)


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


@router.post(
    "/login",
    summary="Autenticar usuário",
    description=(
        "Recebe e-mail e senha em JSON e retorna um JWT de acesso. "
        "Use o token no cabeçalho Authorization: Bearer <token>. "
        "E-mail inexistente e senha incorreta retornam a mesma mensagem."
    ),
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Credenciais válidas; token de acesso emitido."},
        401: {
            "description": "E-mail ou senha inválidos.",
            "content": {
                "application/json": {
                    "example": {"detail": "E-mail ou senha inválidos."},
                },
            },
        },
    },
)
def login(
    data: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        user = authenticate_user(db, data)
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=create_access_token(user.id))


@router.get(
    "/me",
    summary="Consultar usuário autenticado",
    description=(
        "Retorna os dados públicos do usuário identificado pelo Bearer token. "
        "Token ausente, inválido ou expirado, ou usuário inexistente, retorna 401."
    ),
    response_model=UserResponse,
    responses={
        200: {"description": "Dados do usuário autenticado."},
        401: {
            "description": "Credenciais de autenticação ausentes ou inválidas.",
            "content": {
                "application/json": {
                    "example": {"detail": "Não foi possível validar as credenciais."},
                },
            },
        },
    },
)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user
