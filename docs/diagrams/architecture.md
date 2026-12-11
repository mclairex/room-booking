# Diagrama de arquitetura — Sala Livre

Visão dos componentes existentes no repositório e de onde cada um é executado em produção. Detalhes das camadas em [../architecture.md](../architecture.md) e justificativas em [../decisions.md](../decisions.md).

```mermaid
flowchart LR
    subgraph Cliente
        U([Usuário])
        BR[Navegador]
        SW[Swagger UI<br/>/docs]
    end

    subgraph Vercel["Vercel — frontend (bônus)"]
        direction TB
        PG["Páginas React<br/>/login, /cadastro, /agenda"]
        RH["Route Handlers /api/*<br/>proxy autenticado"]
        CK["Cookie HttpOnly<br/>sala_livre_session"]
    end

    subgraph Render["Render — backend"]
        direction TB
        MW["Tratamento de erros<br/>(core/errors.py)"]
        RT["Routers<br/>auth · rooms · reservations · users"]
        DEP["Dependências<br/>get_current_user · require_admin"]
        SC["Schemas Pydantic<br/>validação de entrada e saída"]
        SV["Services<br/>regras de negócio e transações"]
        MD["Models SQLAlchemy"]
    end

    subgraph Neon["Neon — banco de dados"]
        DB[("PostgreSQL<br/>users · rooms · reservations<br/>exclusion constraint R1")]
    end

    U --> BR
    BR -- "HTTPS (mesma origem)<br/>páginas e fetch /api/*" --> PG
    BR -- "fetch /api/* + cookie" --> RH
    RH -. lê/grava .-> CK
    RH -- "HTTPS servidor-a-servidor<br/>Authorization: Bearer JWT<br/>(API_BASE_URL)" --> MW
    U -. avaliação direta .-> SW
    SW -- "HTTPS + Bearer JWT" --> MW
    MW --> RT
    RT --> DEP
    RT --> SC
    RT --> SV
    SV --> MD
    MD -- "psycopg · READ COMMITTED<br/>lock_timeout" --> DB
```

## Limites entre os componentes

- **Navegador → Next.js**: o navegador fala apenas com o próprio domínio do frontend. O JWT fica em cookie HttpOnly e nunca chega ao JavaScript da página. Gravações (`POST`/`PATCH`) exigem `Origin` igual ao do próprio site ([frontend/lib/request-origin.ts](../../frontend/lib/request-origin.ts)).
- **Next.js → FastAPI**: os Route Handlers ([frontend/app/api/](../../frontend/app/api/)) leem o cookie e repassam a requisição ao backend com `Authorization: Bearer`, a partir do servidor. Por isso o backend não precisa de CORS. Falhas de conexão, tempo limite de 8 s ([frontend/lib/auth-server.ts](../../frontend/lib/auth-server.ts)) ou respostas 5xx do backend são devolvidas ao navegador como 503 ([frontend/lib/backend-proxy.ts](../../frontend/lib/backend-proxy.ts)).
- **FastAPI**: routers tratam HTTP e traduzem exceções de domínio em códigos de status; schemas validam formato, duração (R3) e janela de horário (R4); services aplicam as regras que dependem do estado do banco (R2, R5, R6, R7) dentro de transações com bloqueios de linha.
- **PostgreSQL**: garante a R1 por meio da exclusion constraint `ex_reservations_no_overlap` e mantém CHECKs de duração, status e consistência do cancelamento.
- **Execução local**: o `docker-compose.yml` sobe somente `db` (PostgreSQL 16) e `backend`. O frontend é executado separadamente com `npm run dev`.

Não há fila, cache, serviço de autenticação externo ou camada de repositório: o diagrama mostra todos os componentes existentes.
