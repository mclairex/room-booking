from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.db.session import get_db
from app.models.room import Room
from app.schemas.availability import AvailabilityQuery, AvailabilityResponse
from app.schemas.error import ValidationErrorResponse
from app.schemas.room import RoomCreate, RoomResponse
from app.services.availability import get_room_availability
from app.services.room import (
    RoomNotFoundError,
    create_room,
    deactivate_room,
    list_rooms,
    update_room,
)


router = APIRouter(prefix="/rooms", tags=["Salas"])


@router.get(
    "/{room_id}/availability",
    summary="Consultar disponibilidade da sala",
    description=(
        "Consulta os intervalos livres entre 07:00 e 20:00 da data informada, "
        "no fuso America/Fortaleza. Informe date no formato AAAA-MM-DD. "
        "Acesso para usuários e administradores autenticados. "
        "Considera somente reservas ativas; não expõe dados de seus responsáveis. "
        "Salas inativas retornam is_active=false e lista vazia. "
        "O resultado representa o dia inteiro, inclusive em consultas de datas passadas, "
        "e os intervalos são serializados em UTC. Não garante uma reserva futura."
    ),
    response_model=AvailabilityResponse,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {"description": "Disponibilidade da sala na data consultada."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        404: {"description": "Sala não encontrada."},
        422: {"model": ValidationErrorResponse, "description": "Identificador ou data inválidos."},
    },
)
def read_room_availability(
    room_id: Annotated[int, Path(gt=0, le=2_147_483_647)],
    query: Annotated[AvailabilityQuery, Query()],
    db: Session = Depends(get_db),
) -> AvailabilityResponse:
    try:
        return get_room_availability(db, room_id, query.date)
    except RoomNotFoundError:
        raise HTTPException(status_code=404, detail="Sala não encontrada.") from None


@router.get(
    "",
    summary="Listar salas",
    description=(
        "Lista todas as salas, ativas e inativas, em ordem crescente de ID. "
        "Disponível para usuários e administradores autenticados. "
        "Retorna uma lista vazia quando não há salas cadastradas."
    ),
    response_model=list[RoomResponse],
    dependencies=[Depends(get_current_user)],
    responses={
        200: {"description": "Lista de salas cadastradas."},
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
def get_rooms(db: Session = Depends(get_db)) -> list[Room]:
    return list_rooms(db)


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


@router.put(
    "/{room_id}",
    summary="Editar sala",
    description=(
        "Atualiza os dados de uma sala. Acesso exclusivo de administradores. "
        "Informe nome, capacidade e localização; omitir o número ou enviar null "
        "remove o número existente. O status da sala é preservado e is_active "
        "não é aceito na entrada."
    ),
    response_model=RoomResponse,
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Sala atualizada com sucesso."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        403: {"description": "Usuário autenticado sem permissão administrativa."},
        404: {
            "description": "Sala não encontrada.",
            "content": {
                "application/json": {"example": {"detail": "Sala não encontrada."}},
            },
        },
    },
)
def edit_room(
    room_id: Annotated[int, Path(gt=0, le=2_147_483_647)],
    data: RoomCreate,
    db: Session = Depends(get_db),
) -> Room:
    try:
        return update_room(db, room_id, data)
    except RoomNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala não encontrada.",
        ) from None


@router.patch(
    "/{room_id}/deactivate",
    summary="Desativar sala",
    description=(
        "Desativa uma sala sem excluir ou cancelar suas reservas existentes. "
        "Acesso exclusivo de administradores. Não exige corpo de requisição. "
        "Se a sala já estiver inativa, retorna a sala inativa com sucesso."
    ),
    response_model=RoomResponse,
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Sala inativa, com reservas existentes preservadas."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        403: {"description": "Usuário autenticado sem permissão administrativa."},
        404: {
            "description": "Sala não encontrada.",
            "content": {
                "application/json": {"example": {"detail": "Sala não encontrada."}},
            },
        },
    },
)
def disable_room(
    room_id: Annotated[int, Path(gt=0, le=2_147_483_647)],
    db: Session = Depends(get_db),
) -> Room:
    try:
        return deactivate_room(db, room_id)
    except RoomNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala não encontrada.",
        ) from None
