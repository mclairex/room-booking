# Registro de Decisões Técnicas — Sala Livre

## 1. Objetivo

Este documento registra as decisões técnicas e arquiteturais relevantes do projeto, incluindo suas motivações, alternativas consideradas, consequências e trade-offs.

## ADR-001 — Utilização de Monorepo

**Status:** Aceita

### Contexto

O projeto prevê uma API backend e uma aplicação frontend, que possuem responsabilidades distintas, mas fazem parte do mesmo sistema.

### Decisão

Utilizar um único repositório Git, mantendo backend e frontend em diretórios independentes.

### Justificativa

- Centralização do versionamento.
- Facilidade de manutenção.
- Documentação compartilhada.
- Simplificação da configuração e avaliação do projeto.

### Alternativa considerada

Utilização de repositórios independentes para backend e frontend.

### Trade-offs

O Monorepo exige organização adequada das dependências e configurações de cada aplicação.

Considerando o tamanho do projeto, a centralização apresenta benefícios superiores à complexidade adicional.

---

## ADR-002 — Utilização de FastAPI

**Status:** Proposta

### Contexto

O backend necessita disponibilizar uma API REST com validação de dados, autenticação e documentação dos endpoints.

### Decisão proposta

Utilizar Python com FastAPI.

### Justificativa

- Suporte à tipagem e validação de dados.
- Geração automática de documentação OpenAPI.
- Facilidade de integração com SQLAlchemy.
- Familiaridade com o ecossistema Python.
- Adequação ao escopo do projeto.

### Alternativas consideradas

Django, Flask e frameworks do ecossistema Node.js.

### Trade-offs

O FastAPI exige a configuração explícita de componentes como persistência, migrations e autenticação.

Essa flexibilidade permite maior controle sobre a organização da aplicação.

---

## ADR-003 — Utilização de PostgreSQL

**Status:** Proposta

### Contexto

O sistema exige um banco relacional capaz de garantir a integridade dos dados e tratar operações concorrentes.

### Decisão proposta

Utilizar PostgreSQL como banco de dados principal.

### Justificativa

- Suporte a transações ACID.
- Recursos de controle de concorrência.
- Restrições de integridade.
- Suporte a intervalos temporais e exclusion constraints.
- Integração com SQLAlchemy e Alembic.

### Alternativas consideradas

MySQL e SQLite.

### Trade-offs

O PostgreSQL exige a configuração de um serviço de banco de dados, adicionando complexidade ao ambiente local.

O Docker Compose será utilizado para simplificar essa configuração.

---

## ADR-004 — Arquitetura em camadas

**Status:** Proposta

### Contexto

A aplicação precisa manter regras de negócio organizadas e independentes das responsabilidades relacionadas ao protocolo HTTP.

### Decisão proposta

Adotar uma arquitetura em camadas, separando routers, schemas, services, models e configurações compartilhadas.

### Justificativa

- Separação de responsabilidades.
- Facilidade de manutenção.
- Organização das regras de negócio.
- Facilidade de implementação de testes.
- Complexidade proporcional ao escopo.

### Alternativas consideradas

Implementação sem separação explícita de camadas e adoção integral de arquiteturas mais complexas.

### Trade-offs

A arquitetura em camadas introduz uma quantidade adicional de arquivos, mas permite melhor organização sem exigir abstrações excessivas.

---

## ADR-005 — Separação entre status e disponibilidade das salas

**Status:** Aceita

### Contexto

Uma sala pode estar administrativamente ativa ou inativa, independentemente de estar ocupada em determinado horário.

### Decisão

Representar o status administrativo por meio de um atributo booleano `is_active`.

Calcular a disponibilidade a partir das reservas existentes, sem armazenar um atributo fixo de ocupação.

### Justificativa

- Evitar duplicação de informações.
- Evitar inconsistências entre reservas e ocupação.
- Preservar a distinção entre estado administrativo e disponibilidade temporal.

### Trade-offs

A disponibilidade deverá ser calculada durante a consulta, considerando os intervalos das reservas ativas.

---

## ADR-006 — Priorização do backend

**Status:** Aceita

### Contexto

Os requisitos obrigatórios do desafio concentram-se na API, nas regras de negócio, na integridade dos dados e nos testes automatizados.

### Decisão

Priorizar a implementação e validação do backend antes do desenvolvimento do frontend.

### Justificativa

- Garantir o atendimento aos requisitos obrigatórios.
- Reduzir riscos relacionados ao prazo.
- Priorizar os critérios de maior peso na avaliação.

### Trade-offs

O frontend poderá possuir um escopo reduzido ou não ser entregue caso o tempo disponível seja insuficiente.

---

## Decisões pendentes

- Estratégia definitiva de controle de concorrência.
- Representação dos papéis de acesso.
- Estratégia de armazenamento e conversão de datas e horários.
- Provisionamento inicial de administradores.
- Formato padronizado de erros.
- Estratégia de paginação.
- Comportamento da consulta de disponibilidade para salas inativas.
- Estratégia de gerenciamento de transações.

## Modelo para novas decisões

### ADR-XXX — Título da decisão

**Status:** Proposta / Aceita / Rejeitada / Substituída

#### Contexto

Descrição do problema que motivou a decisão.

#### Decisão

Descrição da abordagem adotada.

#### Justificativa

Motivos técnicos que fundamentam a escolha.

#### Alternativas consideradas

Descrição das alternativas avaliadas.

#### Trade-offs

Benefícios, limitações e consequências da decisão.