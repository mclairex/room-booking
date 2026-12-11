# Arquitetura de Software — Sala Livre

## 1. Visão geral

O Sala Livre será desenvolvido utilizando uma arquitetura de repositório Monorepo, mantendo as aplicações de backend e frontend em um único repositório Git.

As aplicações possuirão responsabilidades, dependências e ambientes de execução independentes.

O backend será responsável pela autenticação, autorização, processamento das regras de negócio e persistência dos dados.

O frontend será responsável pela apresentação das informações e interação dos usuários com a API.

Na autenticação implementada, as telas React enviam requisições para rotas de servidor do Next.js, que chamam o FastAPI. O JWT permanece em cookie HttpOnly; a agenda valida a sessão pelo endpoint `/auth/me`. Login, cadastro, listagem de salas, disponibilidade e criação/listagem/cancelamento de reservas estão integrados. As rotas usam a mesma fronteira de servidor, sem expor o JWT ao JavaScript, e as gravações validam a origem. Administradores também têm filtros e cancelamento de reservas da equipe, gerenciamento de salas (cadastro, edição e desativação) e um painel de controle de usuários. As ADRs 022, 023 e 024 detalham as decisões e seus limites.

## 2. Stack tecnológica

### Backend

- Python 3.12
- FastAPI
- SQLAlchemy
- Alembic
- Pydantic
- PostgreSQL
- Psycopg
- JWT
- Argon2
- Pytest

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS

### Infraestrutura e ferramentas

- Docker
- Docker Compose
- Git
- GitHub
- OpenAPI/Swagger

A stack representa a proposta tecnológica inicial e deverá ser atualizada caso ocorram alterações durante o desenvolvimento.

## 3. Estrutura planejada do repositório

```
sala-livre/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routers/
│   │   ├── services/
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── alembic.ini
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
├── docs/
│   ├── requirements.md
│   ├── architecture.md
│   ├── decisions.md
│   ├── database.md
│   ├── ai-usage.md
│   └── diagrams/
├── AGENTS.md
├── CLAUDE.md
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

A estrutura deverá evoluir de acordo com as necessidades reais do projeto. Diretórios e abstrações não deverão ser criados sem uma responsabilidade definida.

## 4. Arquitetura do backend

O backend adotará uma arquitetura em camadas, priorizando a separação de responsabilidades, a legibilidade e a facilidade de manutenção.

### 4.1. Routers

Responsáveis por:

- Definir os endpoints da API.
- Receber requisições HTTP.
- Aplicar dependências de autenticação e autorização.
- Encaminhar operações para a camada de serviços.
- Retornar respostas HTTP adequadas.

Os routers não deverão concentrar regras de negócio complexas.

### 4.2. Schemas

Responsáveis por:

- Definir contratos de entrada e saída.
- Validar tipos e formatos dos dados.
- Serializar respostas.
- Impedir a exposição indevida de informações sensíveis.

### 4.3. Services

Responsáveis por:

- Implementar as regras de negócio.
- Coordenar operações de persistência.
- Gerenciar os limites das transações.
- Garantir o cumprimento das restrições funcionais.

### 4.4. Models

Responsáveis por:

- Representar as entidades persistidas no banco.
- Definir relacionamentos entre entidades.
- Representar restrições de integridade.
- Realizar o mapeamento objeto-relacional por meio do SQLAlchemy.

### 4.5. Database

Responsável por:

- Configurar a conexão com o PostgreSQL.
- Gerenciar sessões de banco de dados.
- Disponibilizar mecanismos de persistência.
- Garantir a integridade das informações.

Os modelos utilizam a base declarativa do SQLAlchemy e as alterações de schema são versionadas pelo Alembic. A configuração é lida do `.env` da raiz. Os instantes utilizam `TIMESTAMPTZ`; o fuso de negócio de Teresina/Piauí é representado por `America/Fortaleza` nas configurações da aplicação e das conexões PostgreSQL.

### 4.6. Core

Responsável pelas configurações e mecanismos compartilhados da aplicação, incluindo:

- Variáveis de ambiente.
- Configurações de segurança.
- Autenticação.
- Tratamento de exceções.

Uma camada de repositories poderá ser introduzida caso exista uma necessidade concreta de isolamento ou reutilização das operações de persistência.

### 4.7. Execução e configuração

O Compose executa PostgreSQL e backend. A API aguarda o banco saudável, aplica as migrations versionadas e inicia Uvicorn sem reload, como usuário de sistema sem root. O build não copia `.env` ou ambiente virtual. Portas externas são configuradas por `POSTGRES_PORT` e `API_PORT`; a rede interna usa `db:5432`. Configuração de API e Alembic compartilha o objeto URL do SQLAlchemy, com overrides opcionais de host/porta que preservam as credenciais. A inicialização automática de migrations atende a uma única instância; réplicas exigem coordenação separada.

O prazo padrão de conexão é 5 segundos; a aplicação usa lock_timeout de 5000 ms, ambos configuráveis. Essas opções limitam a espera por recursos e não alteram regras de negócio nem introduzem repetição automática. Detalhes e limites estão nas ADRs 020 e 021.

## 5. Modelagem de dados

O sistema possuirá inicialmente três entidades principais:

### Users

Responsável pelo armazenamento dos usuários, credenciais e papéis de acesso.

### Rooms

Responsável pelo armazenamento das salas de reunião e seus estados administrativos.

### Reservations

Responsável pelo armazenamento das reservas, seus horários, usuários, salas e estados.

### Relacionamentos

- Um usuário pode possuir várias reservas.
- Uma sala pode possuir várias reservas.
- Cada reserva pertence a um usuário e a uma sala.

O dicionário de dados, as constraints, os índices e a distinção entre definições implementadas e propostas estão em [database.md](database.md). Esse documento centraliza os detalhes da persistência.

## 6. Segurança

A aplicação deverá:

- Armazenar senhas utilizando hash seguro.
- Utilizar autenticação baseada em token.
- Validar permissões no backend.
- Impedir a elevação indevida de privilégios.
- Proteger credenciais por meio de variáveis de ambiente.
- Impedir a exposição de senhas e hashes nas respostas da API.

### 6.1. Tratamento de erros HTTP

O tratamento transversal preserva `detail` textual nos erros de negócio e retorna validações como uma lista de `loc`, `msg` e `type`, sem ecoar entradas ou contexto interno. Mensagens comuns são em português e os cabeçalhos de autenticação/método são preservados. Handlers de persistência retornam 503 operacional ou 500 genérico; um middleware contém falhas inesperadas antes de propagá-las ao servidor. O OpenAPI publica os schemas correspondentes. A URL do banco e a chave JWT são ocultadas da representação/serialização normal de configurações. Os controles de autorização continuam nos endpoints/dependências e serviços existentes.

## 7. Concorrência e integridade

A aplicação deverá garantir que reservas simultâneas não produzam conflitos de horários.

A estratégia deverá considerar mecanismos transacionais e restrições oferecidas pelo PostgreSQL.

Também deverão ser consideradas condições de corrida relacionadas ao limite de reservas por usuário e à desativação de salas.

A solução definitiva deverá ser registrada em `docs/decisions.md`.

As estratégias estão detalhadas em [database.md](database.md) e nas ADRs 016, 018 e 019. A criação de reservas usa READ COMMITTED, bloqueia usuário e sala nessa ordem, valida o estado após o bloqueio e confirma a escrita na mesma transação. A desativação também bloqueia e relê a sala. O cancelamento bloqueia solicitante, sala e reserva nessa ordem, verifica autorização e antecedência mínima e preserva a auditoria em uma única transação. A migration `0003` adiciona a exclusion constraint contra sobreposição e o índice parcial para a contagem de reservas futuras. A referência temporal usa `clock_timestamp()` após as esperas. R1 a R7 possuem implementação e testes. A disponibilidade consulta status e reservas ativas em um único snapshot, calcula lacunas no horário de funcionamento e não reserva ou bloqueia os períodos mostrados.

## 8. Estratégia de testes

Os testes deverão contemplar:

- Regras de negócio R1 a R7.
- Autenticação e autorização.
- Validação dos dados de entrada.
- Tratamento de erros.
- Integridade dos dados.
- Requisições concorrentes.

Os testes de integração relacionados à concorrência deverão utilizar PostgreSQL, evitando diferenças de comportamento entre bancos de dados.

## 9. Princípios de engenharia

O desenvolvimento deverá priorizar:

- KISS — Simplicidade.
- YAGNI — Implementação proporcional às necessidades.
- DRY — Redução de duplicações relevantes.
- SOLID — Aplicação adequada dos princípios de orientação a objetos.
- Separation of Concerns — Separação de responsabilidades.
- Segurança e integridade dos dados.

Não deverão ser introduzidas abstrações, dependências ou padrões arquiteturais sem justificativa técnica.

## 10. Implantação

Em produção, o frontend roda na Vercel, o backend no Render e o banco no Neon, todos em planos gratuitos (ADR-029). Localmente, o Compose sobe somente PostgreSQL e backend; o frontend roda com `npm run dev`. Diagramas: [arquitetura](diagrams/architecture.md), [sequência da criação de reserva](diagrams/reservation-sequence.md) e [entidade-relacionamento](database.md#3-diagrama-entidade-relacionamento).

## 11. Documentação

Este documento deverá permanecer consistente com a arquitetura efetivamente implementada.

Alterações arquiteturais relevantes deverão ser registradas em `docs/decisions.md`.
