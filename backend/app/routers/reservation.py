from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.error import ErrorResponse, ValidationErrorResponse
from app.schemas.reservation import (
    ReservationCancellationResponse,
    ReservationCreate,
    ReservationListQuery,
    ReservationPage,
    ReservationResponse,
)
from app.services.reservation import (
    ReservationCancellationForbiddenError,
    ReservationConflictError,
    ReservationFilterForbiddenError,
    ReservationNotFoundError,
    ReservationPeriodError,
    ReservationTemporarilyUnavailableError,
    create_reservation,
    cancel_reservation,
    list_reservations,
)
from app.services.room import RoomNotFoundError


router = APIRouter(prefix="/reservations", tags=["Reservas"])


@router.patch(
    "/{reservation_id}/cancel",
    summary="Cancelar reserva",
    description=(
        "Cancela uma reserva com pelo menos uma hora de antecedência. "
        "Usuários podem cancelar somente suas reservas; administradores podem cancelar qualquer uma. "
        "A antecedência também é obrigatória para administradores e é verificada após os bloqueios. "
        "Sem corpo de requisição. Preserva o registro e informa quem cancelou e quando. "
        "Repetir um cancelamento autorizado retorna os dados originais, sem nova alteração."
    ),
    response_model=ReservationCancellationResponse,
    responses={
        200: {"description": "Reserva cancelada, com histórico preservado."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        403: {"description": "Sem permissão para cancelar esta reserva."},
        404: {"description": "Reserva não encontrada."},
        409: {"description": "Antecedência insuficiente ou reserva alterada durante a operação."},
        422: {"model": ValidationErrorResponse, "description": "Identificador inválido."},
        503: {"model": ErrorResponse, "description": "Falha temporária na transação; tente novamente."},
    },
)
def cancel_existing_reservation(
    reservation_id: Annotated[int, Path(gt=0, le=2_147_483_647)],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Reservation:
    try:
        return cancel_reservation(db, current_user.id, reservation_id)
    except ReservationNotFoundError:
        raise HTTPException(status_code=404, detail="Reserva não encontrada.") from None
    except ReservationCancellationForbiddenError:
        raise HTTPException(status_code=403, detail="Você não tem permissão para cancelar esta reserva.") from None
    except ReservationConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
    except ReservationTemporarilyUnavailableError:
        raise HTTPException(
            status_code=503, detail="Não foi possível cancelar a reserva agora. Tente novamente."
        ) from None


@router.get(
    "",
    summary="Listar reservas",
    description=(
        "Usuários consultam somente suas reservas; administradores consultam todas. "
        "Inclui reservas ativas, canceladas e passadas. Ordenação por início e ID. "
        "page começa em 1; page_size tem padrão 20 e máximo 100. "
        "Filtros room_id, user_id, date_from e date_to são exclusivos de administradores. "
        "Datas no formato AAAA-MM-DD incluem todo o dia em America/Fortaleza. "
        "Retorna reservas que tenham algum trecho dentro do período consultado."
    ),
    response_model=ReservationPage,
    responses={
        200: {"description": "Página de reservas visíveis ao usuário autenticado."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        403: {"description": "Filtros disponíveis apenas para administradores."},
        422: {"model": ValidationErrorResponse, "description": "Parâmetros de paginação ou filtros inválidos."},
    },
)
def get_reservations(
    query: Annotated[ReservationListQuery, Query()],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReservationPage:
    try:
        return list_reservations(db, current_user, query)
    except ReservationFilterForbiddenError:
        raise HTTPException(
            status_code=403, detail="Os filtros de reservas estão disponíveis apenas para administradores."
        ) from None


@router.post(
    "",
    summary="Criar reserva",
    description=(
        "Cria uma reserva para o usuário autenticado, inclusive administradores. "
        "Datas ISO 8601 devem incluir offset ou Z; a resposta usa UTC. "
        "Duração de 30 minutos a 4 horas, no mesmo dia, entre 07:00 e 20:00 "
        "em America/Fortaleza. Permite até três reservas ativas futuras por usuário. "
        "Intervalos adjacentes são permitidos; salas inativas não aceitam novas reservas."
    ),
    response_model=ReservationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Reserva criada com status active."},
        401: {"description": "Credenciais de autenticação ausentes ou inválidas."},
        404: {"description": "Sala não encontrada."},
        409: {"description": "Sobreposição de horários, limite atingido ou sala inativa."},
        422: {"model": ValidationErrorResponse, "description": "Dados ou período inválidos, incluindo início no passado."},
        503: {"model": ErrorResponse, "description": "Conflito temporário na transação; tente novamente."},
    },
)
def register_reservation(
    data: ReservationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Reservation:
    try:
        return create_reservation(db, current_user.id, data)
    except RoomNotFoundError:
        raise HTTPException(status_code=404, detail="Sala não encontrada.") from None
    except ReservationConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
    except ReservationPeriodError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except ReservationTemporarilyUnavailableError:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível concluir a reserva agora. Tente novamente.",
        ) from None
