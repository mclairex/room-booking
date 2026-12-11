# Sala Livre

API REST para reserva de salas de reunião, com frontend em Next.js. Substitui uma planilha compartilhada em que duas pessoas conseguiam reservar a mesma sala no mesmo horário: aqui, o próprio banco de dados recusa reservas sobrepostas, inclusive quando as requisições chegam ao mesmo tempo.

Desenvolvido para o desafio técnico de Desenvolvedor Web da GreenWave.

## Demonstração em produção

| Serviço | Endereço | Hospedagem |
|---|---|---|
| Aplicação (frontend) | https://room-booking-kappa-teal.vercel.app/ | Vercel (Next.js) |
| API (backend) | https://room-booking-pu36.onrender.com/ | Render (FastAPI) |
| Swagger | https://room-booking-pu36.onrender.com/docs | Render |
| Banco de dados | — | Neon (PostgreSQL) |

Para avaliar, crie uma conta comum pela tela de cadastro ou por `POST /auth/register`. O ambiente público não tem dados de demonstração nem credenciais administrativas publicadas: o cadastro público só cria usuários com papel `user`. O primeiro administrador é criado por linha de comando, e a partir dele outros administradores podem promover contas pelo painel de controle. Como a promoção depende de um administrador disponível no momento do teste, a forma garantida de avaliar as funções administrativas (salas, filtros, painel de usuários) é a [execução local](#execução-local), em que o próprio avaliador cria o administrador e pode testar a promoção de outras contas.

### Limitações do ambiente de produção

A publicação usa planos gratuitos. O serviço do Render é suspenso após cerca de 15 minutos sem uso, e a primeira requisição seguinte espera a reinicialização (cold start). Nesta revisão, a primeira chamada à raiz da API levou cerca de 44 segundos.

Durante os testes em produção, essa situação foi observada com respostas HTTP 503 na aplicação. O comportamento é compatível com o proxy do frontend, que encerra a chamada ao backend após 8 segundos e devolve 503 ([frontend/lib/auth-server.ts](frontend/lib/auth-server.ts), [frontend/lib/backend-proxy.ts](frontend/lib/backend-proxy.ts)), mas a causa não foi comprovada por logs. Se isso acontecer:

1. Acesse https://room-booking-pu36.onrender.com/.
2. Aguarde a resposta `{"message": "Sala Livre API is running"}`.
3. Volte à aplicação e tente de novo.

Os planos gratuitos foram escolhidos para publicar o projeto sem custo de hospedagem. Não há garantia de disponibilidade contínua.

## Funcionalidades

Requisitos obrigatórios (API):

- **Autenticação**: cadastro, login com JWT e `GET /auth/me`; senhas com hash Argon2id.
- **Perfis `user` e `admin`**: o papel é lido do banco a cada requisição.
- **Salas**: cadastro, edição e desativação por administradores; listagem para todos. A desativação preserva as reservas existentes.
- **Reservas**: criação, listagem paginada (usuário vê as próprias; administrador vê todas, com filtros por sala, usuário e período) e cancelamento lógico, com registro de quem cancelou e quando.
- **Disponibilidade**: `GET /rooms/{id}/availability?date=AAAA-MM-DD` retorna os intervalos livres do dia entre 07:00 e 20:00.
- **Regras R1 a R7** aplicadas e testadas (ver [Testes](#testes-automatizados)).

Além do enunciado:

- **Gestão de papéis**: `GET /users` e `PATCH /users/{id}/role` para administradores, sem permitir remover o último administrador.
- **Frontend (bônus)**: login e cadastro, agenda com visões de mês, semana e dia, modal de reserva com linha do tempo do dia, minhas reservas, reservas da equipe com filtros, administração de salas, painel de usuários e tour de primeiro acesso. Detalhes em [frontend/README.md](frontend/README.md).
- **Deploy público (bônus)**: Vercel, Render e Neon.

## Stack

| Responsabilidade | Tecnologias |
|---|---|
| Frontend | Next.js 16.5, React 19.3, TypeScript 5, Tailwind CSS 4.3, driver.js (tour) |
| Backend | Python 3.12, FastAPI 0.165, Pydantic 2.14, Uvicorn |
| Banco de dados | PostgreSQL 16 (local, imagem `postgres:16`); Neon em produção |
| ORM e migrations | SQLAlchemy 2.1, Alembic 1.20, psycopg 3.3 |
| Autenticação e segurança | PyJWT (HS256), pwdlib com Argon2id, cookie HttpOnly no frontend |
| Testes | Pytest 9 (backend); `node:test` e smoke test HTTP (frontend) |
| Infraestrutura | Docker, Docker Compose; Vercel, Render e Neon |

Versões conferidas em [backend/requirements.txt](backend/requirements.txt), [frontend/package.json](frontend/package.json), [backend/Dockerfile](backend/Dockerfile) e [docker-compose.yml](docker-compose.yml).

## Execução local

### Pré-requisitos

- Docker com Docker Compose v2 (backend e banco).
- Node.js 22.18 ou superior, somente para o frontend opcional.

### Backend e banco

```bash
git clone https://github.com/mclairex/room-booking.git
cd room-booking
docker compose up --build
```

O comando sobe o PostgreSQL e a API, espera o banco ficar saudável e aplica as migrations (`alembic upgrade head`) antes de iniciar o Uvicorn. Não é preciso criar `.env`: sem ele, o Compose usa as credenciais de desenvolvimento de [.env.example](.env.example), e o container gera uma chave JWT aleatória na primeira inicialização, guardada no volume `backend_data`.

| Endereço | Descrição |
|---|---|
| http://127.0.0.1:8000/ | API |
| http://127.0.0.1:8000/docs | Swagger |
| `127.0.0.1:55439` | PostgreSQL, acessível do host |

Portas ocupadas podem ser trocadas com `API_PORT` e `POSTGRES_PORT` em um `.env` copiado de `.env.example`. As credenciais de exemplo servem apenas para desenvolvimento local.

### Administrador e dados iniciais

Não há seed. Crie um administrador em outro terminal (a senha é pedida com entrada oculta e nunca é passada como argumento):

```bash
docker compose exec backend python -m app.cli create-admin --name "Admin" --email "admin@example.com"
```

Depois, faça login em `POST /auth/login`, clique em **Authorize** no Swagger, cole o `access_token` e cadastre salas com `POST /rooms`. Usuários comuns se cadastram por `POST /auth/register`. O papel de uma conta existente também pode ser alterado por um administrador em `PATCH /users/{id}/role`.

### Frontend (opcional)

O frontend não faz parte do Compose. O padrão de `API_BASE_URL` no código e em `frontend/.env.example` é a porta 8001, diferente da porta 8000 do Compose; por isso, crie `frontend/.env.local`:

```bash
cd frontend
echo "API_BASE_URL=http://127.0.0.1:8000" > .env.local
npm ci
npm run dev
```

Acesse http://localhost:3000. A variável é lida só pelo servidor Next.js, nunca pelo navegador.

### API sem Docker (opcional)

Com Python 3.12 e apenas o banco no Compose (`docker compose up -d db`), copie `.env.example` para `.env` na raiz e preencha `JWT_SECRET_KEY` com um valor aleatório de pelo menos 32 caracteres (por exemplo, `python -c "import secrets; print(secrets.token_urlsafe(32))"`). Depois, em `backend/` (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

O `.env` é sempre lido da raiz do repositório. Pare o serviço `backend` do Compose antes, pois os dois usam a porta 8000.

## Arquitetura

```mermaid
flowchart LR
    BR[Navegador] -- "HTTPS + cookie HttpOnly" --> FE["Next.js<br/>páginas + Route Handlers<br/>(Vercel)"]
    FE -- "REST + Bearer JWT<br/>servidor a servidor" --> API["FastAPI<br/>routers → services → models<br/>(Render)"]
    SW[Swagger] -- "Bearer JWT" --> API
    API -- "SQLAlchemy / psycopg" --> DB[("PostgreSQL<br/>(Neon)")]
```

Diagramas completos: [arquitetura](docs/diagrams/architecture.md), [entidade-relacionamento](docs/database.md#3-diagrama-entidade-relacionamento) e [sequência da criação de reserva](docs/diagrams/reservation-sequence.md).

### Decisões principais

Cada item tem uma ADR em [docs/decisions.md](docs/decisions.md) com contexto, alternativas e trade-offs.

- **Monorepo** (`backend/`, `frontend/`, `docs/`): uma entrega única, com documentação versionada junto ao código que ela descreve (ADR-001).
- **FastAPI + Pydantic**: as regras que dependem só da requisição (R3, R4, fuso obrigatório) ficam declaradas nos schemas, e o Swagger exigido pelo desafio sai do próprio código (ADR-002).
- **PostgreSQL**: escolhido pela exclusion constraint com `btree_gist`, que resolve a R1 no banco, e por `SELECT ... FOR UPDATE` para R5 e R7. SQLite e MySQL não oferecem a constraint (ADR-003).
- **Camadas simples**: `routers` cuidam de HTTP e status; `services` aplicam regras e controlam transações; `models` mapeiam tabelas; `schemas` validam entrada e saída. Os serviços lançam exceções de domínio e os routers as traduzem. Não há camada de repositório, que não traria ganho neste tamanho de projeto (ADR-004).
- **SQLAlchemy 2 + Alembic**: três migrations versionadas; a `0003` cria a constraint da R1. O container aplica as migrations ao subir, adequado a uma única instância (ADR-007, ADR-021).
- **Autenticação**: Argon2id para senhas; JWT HS256 com apenas o ID do usuário e expiração de 30 minutos. O papel vem do banco a cada requisição, então uma mudança de papel vale imediatamente (ADR-010).
- **Administradores por CLI** (`app.cli create-admin`): sem rota pública de elevação nem senha padrão no repositório (ADR-011).
- **Frontend como proxy**: o navegador fala só com o Next.js; os Route Handlers guardam o JWT em cookie HttpOnly e chamam a API pelo servidor. O token não fica acessível ao JavaScript, gravações exigem a mesma origem e o backend dispensa CORS (ADR-022).
- **Erros padronizados**: `{"detail": "mensagem"}` para erros de negócio e `{"detail": [{loc, msg, type}]}` para validação (422), em português e sem ecoar o valor enviado. Falhas do banco viram 503 ou 500 genéricos, sem SQL nem detalhes do driver (ADR-020).
- **Fuso de negócio fixo**: `America/Fortaleza` (horário de Teresina) para a janela 07:00–20:00 e para "mesmo dia". A API aceita qualquer offset e responde em UTC (ADR-008).
- **Integridade em camadas**: além da constraint da R1, CHECKs garantem duração, domínio dos status e papéis e consistência do cancelamento, mesmo para gravações fora da API ([docs/database.md](docs/database.md#6-restrições-de-integridade)).

## Concorrência e integridade — R1

### O problema

Verificar se o horário está livre e depois gravar não basta: duas requisições simultâneas podem fazer a consulta antes de qualquer gravação, ver o horário livre e gravar as duas.

### A estratégia: o banco proíbe a sobreposição

A migration [0003](backend/alembic/versions/20261208_0003_reservation_concurrency.py) cria uma exclusion constraint, também declarada no [model](backend/app/models/reservation.py):

```sql
ALTER TABLE reservations ADD CONSTRAINT ex_reservations_no_overlap
EXCLUDE USING gist (
    room_id public.gist_int4_ops WITH =,
    tstzrange(start_at, end_at, '[)') WITH &&
) WHERE (status = 'active');
```

Ela proíbe duas linhas com a mesma sala (`=`) e intervalos que se cruzam (`&&`), considerando só reservas ativas.

- `'[)'` inclui o início e exclui o fim: 09:00–10:00 e 10:00–11:00 não conflitam.
- `WHERE status = 'active'`: cancelar libera o horário sem apagar o registro.
- `btree_gist` permite combinar igualdade de inteiro e sobreposição de intervalos no mesmo índice GiST.

O serviço [create_reservation](backend/app/services/reservation.py) **não consulta sobreposição antes do INSERT**. Quem decide é o banco, no momento da gravação.

### Duas requisições simultâneas

1. A transação A insere a reserva. A transação B tenta inserir um intervalo sobreposto na mesma sala.
2. O índice da constraint encontra a linha de A, ainda não confirmada, e B **espera** A terminar.
3. Se A confirmar, B recebe uma violação (`23P01`) da `ex_reservations_no_overlap`. Se A desfizer, B é gravada.
4. O serviço reconhece a violação pelo nome da constraint, faz rollback e a API responde **409** `{"detail": "A sala já possui reserva nesse intervalo."}`. Outros erros de integridade não são confundidos com conflito de horário.

### Transações e bloqueios

As conexões usam READ COMMITTED e `lock_timeout` de 5 s (`DATABASE_LOCK_TIMEOUT_MS`). Na criação, o serviço bloqueia com `SELECT ... FOR UPDATE` o usuário e depois a sala, lê o relógio do banco (`clock_timestamp()`) **depois** da espera e só então valida R2 e R5. Esses bloqueios existem para R5 (contar reservas futuras sem corrida) e R7 (coordenar com a desativação da sala); a R1 não depende deles. Deadlock, timeout de bloqueio ou falha de serialização resultam em rollback e **503**, sem repetição automática.

### Testes que demonstram a estratégia

Em [test_reservation_concurrency.py](backend/tests/test_reservation_concurrency.py), com conexões PostgreSQL independentes disparadas ao mesmo tempo:

- `test_two_users_cannot_confirm_overlapping_reservations`: dois usuários reservam o mesmo horário pelo serviço; apenas um consegue.
- `test_exclusion_constraint_also_serializes_direct_concurrent_inserts`: dois INSERTs diretos, sem os bloqueios do serviço; o banco faz o segundo esperar e o recusa.

Em [test_reservation_database.py](backend/tests/test_reservation_database.py) e [test_reservation_api.py](backend/tests/test_reservation_api.py): sobreposição recusada, casos válidos permitidos (outra sala, horário adjacente, reserva cancelada), resposta 409 com rollback e a migration recusando dados já sobrepostos sem apagá-los.

### Limitações

- A garantia depende do PostgreSQL com `btree_gist`; a role da migration precisa de permissão para criar a extensão.
- R5 e R7 são protegidas pelos bloqueios do serviço, não por constraint: uma gravação direta no banco poderia ignorá-las. A R1 vale até para gravações diretas.
- Os bloqueios serializam criações do mesmo usuário e da mesma sala, aceitável para o volume esperado.
- A disponibilidade (`GET /rooms/{id}/availability`) é informativa e não reserva nada; a criação valida tudo de novo.

## Testes automatizados

### Como executar

Com o banco do Compose em execução, sem instalar Python no host:

```bash
docker compose run --rm --no-deps -v ./backend:/app/backend \
  -e TEST_DATABASE_URL=postgresql+psycopg://room_booking:room_booking@db:5432/room_booking \
  backend python -m pytest -q -p no:cacheprovider --basetemp=/tmp/pytest
```

Ou com um ambiente virtual em `backend/` (PowerShell):

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://room_booking:room_booking@127.0.0.1:55439/room_booking"
.\.venv\Scripts\python.exe -m pytest
```

Os testes de integração criam um schema temporário com nome aleatório e o removem ao final. Sem `TEST_DATABASE_URL`, eles são ignorados (skip), o que não equivale a passar. Nunca aponte essa variável para o banco de produção.

Frontend, dentro de `frontend/`: `npm run test:unit` (Node 22.18+), `npm run test:smoke` (com o frontend rodando) e `npm run build`.

### Resultado verificado nesta revisão (11/12/2026)

- Backend: **402 testes aprovados** com PostgreSQL 16 local, pelo primeiro comando acima.
- Frontend: `npm run test:unit` com **11 testes aprovados**.
- `npm run lint` do frontend: **7 erros e 1 aviso** já existentes, a maioria da regra `react-hooks/set-state-in-effect`. Não foram corrigidos.

### Cobertura por tipo

| Tipo | Arquivos |
|---|---|
| Unitários (schemas, segurança, config, regras puras) | `test_*_schemas.py`, `test_security.py`, `test_config.py`, `test_reservation_cancellation.py`, `test_cli.py` |
| Integração com PostgreSQL (API e serviços) | `test_reservation_api.py`, `test_room_api.py`, `test_room_service.py`, `test_availability.py`, `test_auth_api.py`, `test_auth_service.py`, `test_user_api.py`, `test_api_errors.py` |
| Banco e migrations | `test_database.py`, `test_reservation_database.py` |
| Concorrência | `test_reservation_concurrency.py`, `test_user_concurrency.py` |
| Autenticação e autorização | `test_auth_api.py`, `test_authorization.py`, `test_security.py` e casos 401/403 nos testes de API |
| Frontend | `scripts/period-test.mjs`, `scripts/onboarding-test.mjs` (unitários) e `scripts/smoke-test.mjs` (HTTP) |

### Regras de negócio

| Regra | Descrição | Testes principais |
|---|---|---|
| R1 | Sem sobreposição de reservas ativas na mesma sala, inclusive sob concorrência | `test_two_users_cannot_confirm_overlapping_reservations`, `test_exclusion_constraint_also_serializes_direct_concurrent_inserts`, `test_overlap_conflicts_but_adjacent_and_other_rooms_are_allowed`, `test_constraint_blocks_direct_overlapping_writes_and_allows_other_cases` |
| R2 | Sem reservas no passado | `test_creation_rejects_invalid_request_without_writes[past]`, `test_waiting_request_rechecks_time_after_acquiring_lock` |
| R3 | Duração entre 30 min e 4 h | `test_rejects_invalid_reservation`, `test_accepts_boundaries`, `test_creation_rejects_invalid_request_without_writes[duration]`, CHECK em `test_database.py` |
| R4 | Entre 07:00 e 20:00, no mesmo dia | `test_rejects_invalid_reservation`, `test_accepts_boundaries`, `test_equivalent_offsets_are_compared_as_instants_and_business_day`, `[hours]` |
| R5 | No máximo três reservas ativas futuras | `test_future_reservation_limit_applies_to_all_roles`, `test_cancelled_past_and_ongoing_reservations_do_not_consume_future_limit`, `test_user_with_two_future_reservations_cannot_create_two_more` |
| R6 | Cancelamento com ao menos 1 h de antecedência | `test_cancellation_deadline_exact_boundary`, `test_cancellation_deadline_applies_to_owner_and_admin`, `test_waiting_cancellation_rechecks_one_hour_deadline` |
| R7 | Salas inativas não aceitam reservas | `test_creation_rejects_invalid_request_without_writes[inactive]`, `test_reservation_and_deactivation_obey_commit_order` |

## Decisões sobre requisitos ambíguos

- **Status**: `active` e `cancelled` no código; o frontend exibe em português.
- **R2**: o início precisa ser igual ou posterior ao relógio do banco no momento da gravação; início no passado retorna 422.
- **R4**: começar às 07:00 e terminar às 20:00 em ponto é permitido. "Mesmo dia" e horários são avaliados no fuso de Teresina, qualquer que seja o offset enviado.
- **R5**: contam reservas `active` com início depois de agora; reservas em andamento, passadas ou canceladas não contam.
- **R6**: vale também para administradores, e exatamente uma hora de antecedência é aceita. Repetir o cancelamento de uma reserva já cancelada retorna 200 com os dados originais.
- **Sala inativa**: a disponibilidade retorna lista vazia com `is_active: false`; cancelar reservas existentes continua permitido; não há reativação.
- **Paginação**: aplicada à listagem de reservas, como pede o enunciado. `GET /rooms` e `GET /users` retornam a lista completa.
- **Códigos HTTP**: 409 para conflito com o estado atual (sobreposição, limite, sala inativa, antecedência), 422 para dados inválidos, 503 para timeout de bloqueio ou indisponibilidade do banco.

## Trade-offs aceitos

| Decisão | Motivo e benefício | Consequência aceita |
|---|---|---|
| R1 na exclusion constraint do PostgreSQL | Garantia no banco, válida até para gravações fora da API | Acoplamento ao PostgreSQL e à extensão `btree_gist` |
| R5 e R7 por bloqueios `FOR UPDATE` no serviço | Simples e testável, sem triggers | Gravações diretas no banco podem ignorá-las; criações do mesmo usuário e da mesma sala são serializadas |
| Sem repetição automática em timeout de bloqueio | Comportamento previsível; o cliente decide | O usuário pode receber 503 e precisar tentar de novo |
| Paginação por offset, com contagem e itens em duas consultas | Simples e navegável por número de página | Com escritas simultâneas, o total pode refletir um instante ligeiramente anterior |
| JWT sem refresh nem revogação | Nenhum armazenamento de sessões | O token vale até expirar (30 min); logout só apaga o cookie |
| Papel consultado no banco a cada requisição | Mudanças de papel valem imediatamente | Uma leitura extra por requisição |
| Fuso único (`America/Fortaleza`) | Regras de horário sem ambiguidade | Salas em outros fusos exigiriam fuso por sala |
| Migrations ao subir o container | `docker compose up` funciona sem passos extras | Com várias réplicas, as migrations precisariam de uma etapa separada |
| Chave JWT gerada no volume quando ausente | Execução local sem preparo e sem segredo no repositório | Apagar o volume (`down -v`) invalida os tokens emitidos |
| Calendário consulta a disponibilidade dia a dia | Reaproveita o endpoint exigido, sem criar um específico para a interface | Até 42 requisições por mês exibido |
| Hospedagem em planos gratuitos | Projeto público sem custo de hospedagem | Cold start de dezenas de segundos e possível 503 na primeira requisição |

## O que ficou de fora

**Requisitos obrigatórios**: todos foram implementados e têm testes, conforme a tabela de [regras de negócio](#regras-de-negócio) e a execução registrada acima.

**Bônus do desafio**:

| Bônus | Situação |
|---|---|
| 1. Seed com dados de exemplo | Não implementado |
| 2. Logs estruturados e health check | Não implementado. Existe `GET /`, usado pelo health check do Compose, mas ele não verifica o banco e não há logs estruturados |
| 3. Rate limiting no login | Não implementado |
| 4. Cache de disponibilidade | Não implementado |
| 5. CI com lint e testes | Não implementado |
| 6. Deploy público | Implementado (Vercel, Render, Neon) |
| 7. Frontend | Implementado |

**Limitações conhecidas**: o lint do frontend tem 7 erros e 1 aviso; o frontend não está no Compose; o padrão de `API_BASE_URL` (porta 8001) difere da porta do Compose (8000); não há reativação de salas.

**Com mais tempo**, na ordem de prioridade do desafio:

1. Comando `app.cli seed` com salas e reservas futuras, sem senhas fixas.
2. `GET /health` com `SELECT 1` e logs JSON com ID da requisição, usuário e latência.
3. Limite de tentativas de login por IP e por e-mail, com resposta 429.
4. Cache da disponibilidade por sala e dia, invalidado após o commit de criação, cancelamento e desativação.
5. Workflow de CI com PostgreSQL, `pytest`, lint Python e `npm run lint`/`build`, depois de corrigir o lint do frontend.
6. Frontend como serviço do Compose.

## Uso de inteligência artificial

Durante o desenvolvimento, foram utilizadas ferramentas de inteligência artificial como apoio ao planejamento, estudo, implementação, revisão de código e documentação.

- **ChatGPT:** planejamento do projeto, interpretação dos requisitos, estudo de conceitos técnicos, discussão da modelagem de dados, estratégias de concorrência e orientação durante o processo de hospedagem e diagnóstico de problemas de integração em produção.

- **Codex:** auxílio substancial na implementação do backend e dos testes automatizados, incluindo migrations, gerenciamento de salas, regras de reserva, tratamento de concorrência, disponibilidade e segurança. Também participou da implementação inicial do frontend e da resolução de conflitos de merge.

- **Claude Code:** refatoração e aprimoramento da interface, implementação de funcionalidades complementares do frontend, revisão de conformidade com os requisitos, configuração do ambiente Docker e revisão da documentação técnica.

O detalhamento das atividades, dos arquivos afetados e das validações realizadas está disponível em [docs/ai-usage.md](docs/ai-usage.md).

A responsabilidade pelas decisões técnicas e pela entrega final do projeto é da desenvolvedora.

## Documentação complementar

| Documento | Conteúdo |
|---|---|
| [docs/requirements.md](docs/requirements.md) | Requisitos funcionais, regras R1–R7 e critérios do desafio |
| [docs/architecture.md](docs/architecture.md) | Camadas do backend, segurança e estratégia de testes |
| [docs/database.md](docs/database.md) | Modelagem, DER, dicionário de dados, constraints e concorrência |
| [docs/decisions.md](docs/decisions.md) | ADRs com contexto, alternativas e trade-offs |
| [docs/tasks.md](docs/tasks.md) | Backlog e rastreabilidade das regras |
| [docs/ai-usage.md](docs/ai-usage.md) | Registro detalhado do uso de IA |
| [docs/diagrams/architecture.md](docs/diagrams/architecture.md) | Diagrama de arquitetura |
| [docs/diagrams/reservation-sequence.md](docs/diagrams/reservation-sequence.md) | Sequência da criação de reserva |
| [frontend/README.md](frontend/README.md) | Execução, escopo e organização do frontend |
