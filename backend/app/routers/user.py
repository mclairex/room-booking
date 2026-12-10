from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserResponse, UserRoleUpdate
from app.services.user import (
    LastAdminError,
    SelfRoleChangeError,
    UserNotFoundError,
    list_users,
    update_user_role,
)


router = APIRouter(prefix="/users", tags=["Usuários"])


@router.get(
    "",
    summary="Listar usuários",
    description=(
        "Lista todos os usuários cadastrados, em ordem alfabética. "
        "Acesso exclusivo de administradores."
    ),
    response_model=list[UserResponse],
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Lista de usuários cadastrados."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        403: {"description": "Usuário autenticado sem permissão administrativa."},
    },
)
def get_users(db: Session = Depends(get_db)) -> list[User]:
    return list_users(db)


@router.patch(
    "/{user_id}/role",
    summary="Alterar papel do usuário",
    description=(
        "Altera o papel de um usuário entre user e admin. Acesso exclusivo de "
        "administradores. Um administrador não pode rebaixar a si mesmo, nem "
        "rebaixar o último administrador restante."
    ),
    response_model=UserResponse,
    responses={
        200: {"description": "Papel atualizado com sucesso."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        403: {"description": "Usuário autenticado sem permissão administrativa."},
        404: {
            "description": "Usuário não encontrado.",
            "content": {
                "application/json": {"example": {"detail": "Usuário não encontrado."}},
            },
        },
        409: {
            "description": "Alteração não permitida para este usuário.",
            "content": {
                "application/json": {
                    "example": {"detail": "Não é possível remover o último administrador."},
                },
            },
        },
    },
)
def change_user_role(
    user_id: Annotated[int, Path(gt=0, le=2_147_483_647)],
    data: UserRoleUpdate,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    try:
        return update_user_role(db, user_id, data.role, current_admin)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado.",
        ) from None
    except SelfRoleChangeError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível alterar o próprio papel de administrador.",
        ) from None
    except LastAdminError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível remover o último administrador.",
        ) from None
