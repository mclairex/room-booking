# Diagrama de sequência — Criação de reserva

Fluxo real de `POST /reservations`, desde a interface até o PostgreSQL. Código de referência:

- Frontend: [reservation-form.tsx](../../frontend/components/reservation-form.tsx), [app/api/reservations/route.ts](../../frontend/app/api/reservations/route.ts), [backend-proxy.ts](../../frontend/lib/backend-proxy.ts)
- Backend: [routers/reservation.py](../../backend/app/routers/reservation.py), [core/dependencies.py](../../backend/app/core/dependencies.py), [schemas/reservation.py](../../backend/app/schemas/reservation.py), [services/reservation.py](../../backend/app/services/reservation.py)
- Banco: [migration 0003](../../backend/alembic/versions/20261208_0003_reservation_concurrency.py)

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário
    participant UI as Modal Nova reserva<br/>(React)
    participant RH as Route Handler<br/>POST /api/reservations
    participant API as FastAPI<br/>router + dependências
    participant SV as create_reservation<br/>(service)
    participant DB as PostgreSQL

    U->>UI: escolhe sala, início e fim
    Note over UI: Aviso prévio de período inválido ou conflito,<br/>com base na disponibilidade já carregada.<br/>Apenas experiência de uso: não garante nada.
    UI->>RH: fetch com cookie HttpOnly
    alt Origin diferente do próprio site
        RH-->>UI: 403
    else sem cookie de sessão
        RH-->>UI: 401
    end
    RH->>API: POST /reservations<br/>Authorization: Bearer JWT

    API->>API: get_current_user: valida assinatura, exp e sub
    API->>DB: SELECT users WHERE id = sub
    alt token inválido ou usuário inexistente
        API-->>RH: 401
    end
    API->>API: ReservationCreate (Pydantic)<br/>fuso obrigatório · R3 duração · R4 07:00–20:00 no mesmo dia
    alt dados inválidos
        API-->>RH: 422 {"detail": [{loc, msg, type}]}
    end

    API->>SV: create_reservation(user_id, dados)
    Note over SV,DB: Transação READ COMMITTED<br/>lock_timeout = DATABASE_LOCK_TIMEOUT_MS (5 s)
    SV->>DB: SELECT users ... FOR UPDATE
    SV->>DB: SELECT rooms ... FOR UPDATE
    alt sala inexistente
        SV-->>API: RoomNotFoundError → 404
    else sala inativa (R7)
        SV-->>API: ReservationConflictError → 409
    end
    SV->>DB: SELECT clock_timestamp()
    alt início anterior ao relógio do banco (R2)
        SV-->>API: ReservationPeriodError → 422
    end
    SV->>DB: COUNT reservas active com start_at > agora
    alt já existem 3 (R5)
        SV-->>API: ReservationConflictError → 409
    end

    SV->>DB: INSERT reservations + COMMIT
    rect rgb(235, 245, 235)
        Note over DB: R1 — exclusion constraint ex_reservations_no_overlap<br/>(room_id =, tstzrange(start_at, end_at, '[)') &&) WHERE status = 'active'
        alt outra transação inseriu intervalo sobreposto e ainda não terminou
            DB->>DB: espera o commit ou rollback da outra transação
        end
        alt existe reserva ativa sobreposta confirmada
            DB-->>SV: IntegrityError (23P01, ex_reservations_no_overlap)
            SV->>DB: ROLLBACK
            SV-->>API: ReservationConflictError → 409
        else sem sobreposição
            DB-->>SV: COMMIT confirmado
            SV-->>API: Reservation (refresh)
            API-->>RH: 201 ReservationResponse (UTC, status active)
        end
    end

    alt deadlock, lock_timeout, falha de serialização ou query cancelada
        SV->>DB: ROLLBACK
        SV-->>API: ReservationTemporarilyUnavailableError → 503
    end

    RH-->>UI: repassa o status e o corpo<br/>(5xx ou falha de conexão viram 503)
    UI-->>U: confirmação ou mensagem de erro
```

## Leitura do diagrama

- **A consulta de disponibilidade não protege a R1.** O aviso do modal e o endpoint `GET /rooms/{id}/availability` são informativos. O serviço não faz nenhuma consulta de sobreposição antes do `INSERT`: quem decide é a exclusion constraint, no momento da gravação.
- **Os bloqueios de usuário e sala servem a R5 e R7.** Eles serializam criações do mesmo usuário (contagem de futuras) e coordenam a criação com a desativação da sala. Como duas criações na mesma sala também disputam o bloqueio da sala, na prática a segunda espera a primeira terminar e, ao inserir, recebe a violação da constraint. A garantia da R1 não depende desse bloqueio: o teste `test_exclusion_constraint_also_serializes_direct_concurrent_inserts` grava sem os bloqueios do serviço e a constraint continua recusando a segunda reserva.
- **Relógio lido depois dos bloqueios.** `clock_timestamp()` é consultado após a espera, para que uma requisição que ficou bloqueada não valide R2/R5 com um horário antigo.
- **Ordem dos bloqueios.** Criação: usuário → sala. Cancelamento: solicitante → sala → reserva. A ordem consistente reduz o risco de deadlock; quando ele ocorre mesmo assim, a API responde 503 sem repetir a operação.
