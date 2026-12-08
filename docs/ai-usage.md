# Registro de Utilização de Inteligência Artificial

## 1. Objetivo

Este documento registra as contribuições relevantes de ferramentas de inteligência artificial durante o planejamento, desenvolvimento, revisão e documentação do Sala Livre.

A utilização dessas ferramentas tem como objetivo auxiliar na produtividade, organização e qualidade do desenvolvimento.

## 2. Diretrizes de utilização

- As sugestões geradas por IA deverão ser analisadas antes de sua incorporação ao projeto.
- Alterações relevantes deverão passar por revisão humana.
- Decisões técnicas deverão possuir justificativas documentadas.
- Código gerado ou modificado deverá ser validado por meio de revisão e testes.
- Credenciais, informações sensíveis e segredos não deverão ser compartilhados com ferramentas de IA.
- Resultados de testes não deverão ser registrados como aprovados sem execução efetiva.
- Contribuições relevantes deverão ser registradas neste documento.

## 3. Ferramentas

| Ferramenta | Finalidade |
|---|---|
| ChatGPT | Planejamento, estudo de conceitos, análise de requisitos e elaboração inicial da documentação. |
| Codex | Revisão do repositório, documentação, correções de configuração e persistência e testes de integração. |
| Claude Code | Ferramenta prevista para análise técnica, auxílio na implementação e documentação. |

A inclusão de uma ferramenta nesta seção não significa que ela já tenha sido utilizada na implementação do código.

## 4. Histórico de contribuições

### 05/12/2026 — Planejamento inicial

**Ferramenta:** ChatGPT

**Categoria:** Planejamento e documentação.

**Contribuições:**

- Auxílio na interpretação dos requisitos do desafio técnico.
- Sugestão da stack tecnológica.
- Discussão da modelagem inicial de dados.
- Discussão sobre status e disponibilidade das salas.
- Planejamento das etapas de desenvolvimento.
- Orientação sobre configuração do Monorepo.
- Definição preliminar da estratégia de utilização de agentes.
- Elaboração inicial dos documentos de requisitos, arquitetura, decisões técnicas e acompanhamento de tarefas.

**Validação:** Revisão e aprovação da desenvolvedora pendentes para os documentos e decisões ainda não consolidados.

### 06/12/2026 — Organização do Alembic no backend

**Ferramenta:** Codex.

**Categoria:** Implementação / Revisão / Documentação.

**Objetivo:** Alinhar a localização do Alembic à estrutura prevista em `docs/architecture.md`.

**Contribuição:** Após autorização da desenvolvedora, movimentação de `alembic/` e `alembic.ini` da raiz para `backend/`. Ajuste de `prepend_sys_path` para `%(here)s`, referenciando o diretório da configuração independentemente do diretório de execução.

**Arquivos afetados:** `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/README`, `backend/alembic/script.py.mako` e `docs/ai-usage.md`. O diretório vazio `versions/` foi preservado na movimentação.

**Validação:** Comandos `alembic history` e `alembic heads` executados com sucesso a partir de `backend/` e da raiz (com `-c backend/alembic.ini`). Saída vazia, esperada por ainda não existirem migrations. Nenhum teste automatizado foi executado.

**Observações:** Sem conexão ao banco, geração ou aplicação de migrations. A URL de banco permanece como exemplo e `target_metadata` ainda não está configurado. Nenhum commit ou push foi realizado.

### 06/12/2026 — Modelagem, correções do schema e fuso de Teresina

**Ferramentas:** ChatGPT e Codex.

**Categoria:** Planejamento / Implementação / Revisão / Testes / Documentação.

**Objetivo:** Documentar a modelagem aprovada, corrigir divergências da persistência e configurar a localidade de Teresina/Piauí.

**Contribuição do ChatGPT:** Conforme relato da desenvolvedora, apoio à discussão da modelagem de `users`, `rooms` e `reservations`, revisão de atributos, relacionamentos, constraints, alternativas e propostas de concorrência. Essa atribuição não significa implementação ou testes. O conteúdo inicial de `database.md` foi elaborado nesta conversa com Codex e inserido no arquivo pela desenvolvedora.

**Contribuição do Codex:** Revisão do código e do banco, correção de modelos, defaults e timestamps, configuração por ambiente e criação da migration `0002`, transferindo para ela as adições que estavam na edição local de `0001`. A versão commitada de `0001` foi preservada. Configuração do fuso de Teresina com `America/Fortaleza`, elaboração de testes PostgreSQL e atualização dos documentos. A sugestão anterior `America/Teresina` foi corrigida após Python e PostgreSQL rejeitarem esse identificador e consulta à tzdb confirmar a zona que abrange o Piauí.

**Arquivos afetados:** Modelos de usuários, salas e reservas; `backend/app/core/config.py`; `backend/app/db/session.py`; configuração Alembic e migrations; `backend/tests/test_database.py`; `backend/pytest.ini`; `.env.example`; `docker-compose.yml`; README e documentos de arquitetura, modelagem, decisões, tarefas e utilização de IA. Foi criado `.env` local a partir do exemplo, ignorado pelo Git; nenhuma credencial real foi adicionada ao código.

**Validação:** 14 testes passaram no PostgreSQL, em schemas temporários isolados: criação/reversão das migrations, compatibilidade com a variante local de `0001`, preservação de registros e sequência de IDs, correspondência com o metadata, defaults, fuso, atualização de salas, limites de duração e cancelamentos inconsistentes. A revisão `0002` foi aplicada no banco local, previamente confirmado sem registros. `alembic check` não detectou novas operações; a sessão confirmou `America/Fortaleza`.

**Limitações:** Não foram implementados autenticação, hash Argon2id, endpoints de negócio, exclusion constraint ou bloqueios transacionais. Os testes não representam cobertura completa de R1 a R7. Não foram realizados commits ou pushes.

### 06/12/2026 — Documentação do fluxo de branches

**Ferramenta:** Codex.

**Categoria:** Documentação.

**Objetivo:** Registrar a decisão da desenvolvedora de utilizar `main` para versões estáveis e `dev` para desenvolvimento, integrando módulos após implementação e validação.

**Contribuição:** Organização da decisão na ADR-009, com contexto, justificativas, alternativas e trade-offs. A escolha do fluxo foi fornecida e autorizada pela desenvolvedora.

**Arquivos afetados:** `docs/decisions.md` e `docs/ai-usage.md`.

**Validação:** Revisão do diff e verificação de whitespace. Não se aplica execução de testes de código a esta alteração exclusivamente documental.

**Observações:** Nenhuma branch foi criada ou alterada; nenhum merge, commit ou push foi executado.

### 06/12/2026 — Compartilhamento da fixture de banco nos testes

**Ferramenta:** Codex.

**Categoria:** Revisão / Testes / Documentação.

**Objetivo:** Disponibilizar a fixture `database` para os testes PostgreSQL sem duplicar sua definição.

**Contribuição:** Após autorização da desenvolvedora, remoção da fixture local e dos imports sem uso em `test_database.py`. O arquivo `conftest.py`, já escrito pela desenvolvedora seguindo a orientação anterior, foi preservado e passou a fornecer a fixture automaticamente.

**Arquivos afetados:** `backend/tests/test_database.py` e `docs/ai-usage.md`. O arquivo existente `backend/tests/conftest.py` foi revisado, sem alterações.

**Validação:** Os 14 testes de `test_database.py` passaram com PostgreSQL, usando a fixture compartilhada e schemas temporários isolados.

**Observações:** Sem alterações no serviço de cadastro, commits ou pushes. Os testes específicos do serviço ainda não foram criados.

### 07/12/2026 — Mentoria e testes do serviço de cadastro

**Ferramenta:** Codex.

**Categoria:** Planejamento / Revisão / Testes / Documentação.

**Objetivo:** Revisar a base existente de autenticação e validar incrementalmente o serviço de cadastro, com explicações sobre sessões, transações e rollback e comparações com Laravel.

**Contribuição:** Análise dos requisitos, arquitetura, documentação e código existente, sem alterações iniciais. Orientação para a desenvolvedora escrever o primeiro teste de persistência, papel `user` e hash Argon2id. Após autorização explícita, inclusão do teste de e-mail duplicado, preservação do usuário original e reutilização da sessão após rollback. Registro desta contribuição autorizado posteriormente pela desenvolvedora.

**Arquivos afetados:** `backend/tests/test_auth_service.py` e `docs/ai-usage.md`. O serviço existente em `backend/app/services/auth.py` foi lido, sem alterações.

**Validação:** A desenvolvedora executou o primeiro teste e informou sua aprovação após configurar `TEST_DATABASE_URL`. Após a inclusão do segundo teste, Codex executou `python -m pytest tests/test_auth_service.py -v` no ambiente virtual do backend: dois testes passaram no PostgreSQL, usando schemas temporários isolados. Houve um aviso de permissão ao gravar o cache do Pytest; os testes foram executados e aprovados.

**Limitações:** Esta execução contemplou apenas os dois testes do serviço de cadastro. Não valida endpoints HTTP, login, JWT, autorização ou concorrência de cadastros. Nenhum commit ou push foi executado.

### 08/12/2026 — Listagem de salas

**Ferramenta:** Codex.

**Categoria:** Implementação / Testes / Documentação.

**Objetivo e contribuição:** Implementação de `GET /rooms` para usuários e administradores autenticados, com consulta ordenada por ID no serviço e reutilização de `RoomResponse`. Inclusão de testes HTTP e OpenAPI e documentação do contrato na ADR-013.

**Arquivos afetados:** `backend/app/routers/room.py`, `backend/app/services/room.py`, `backend/tests/test_room_api.py`, `README.md`, `docs/tasks.md`, `docs/decisions.md` e `docs/ai-usage.md`.

**Validação:** Suíte completa executada pelo Python do ambiente virtual: 155 testes aprovados, incluindo sete novos casos da listagem e integração com PostgreSQL em schemas isolados. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** A tentativa inicial de conexão não concluiu; a execução diagnóstica com timeout falhou na preparação do banco. O contêiner estava saudável, mas sem porta publicada. Reaplicar o Compose revelou que a porta 55439 pertence à faixa 55405–55504 reservada pelo Windows. Os testes passaram usando um override temporário na porta 15432 e endereço IPv4 explícito; o serviço foi devolvido ao estado inicial sem porta publicada após a validação. Os arquivos de configuração do projeto foram preservados. Para executar a API localmente, será necessário resolver a porta reservada ou alinhar uma nova porta no Compose e na URL do banco. Sem filtros, paginação ou alterações arquiteturais significativas; edição e desativação não implementadas. Nenhum commit ou push realizado.

### 08/12/2026 — Edição de salas

**Ferramenta:** Codex.

**Categoria:** Implementação / Testes / Documentação.

**Objetivo e contribuição:** Implementação de `PUT /rooms/{room_id}` restrito a administradores. Reutilização de `RoomCreate` e `RoomResponse`, atualização dos dados descritivos com preservação do status e tratamento de sala inexistente. Testes HTTP e de serviço, documentação do contrato e trade-offs na ADR-014.

**Arquivos afetados:** `backend/app/routers/room.py`, `backend/app/services/room.py`, `backend/tests/test_room_api.py`, `backend/tests/test_room_service.py`, `README.md`, `docs/tasks.md`, `docs/decisions.md` e `docs/ai-usage.md`.

**Validação:** Suíte completa executada no ambiente virtual, com PostgreSQL em schemas isolados: 177 testes aprovados em 25,02 segundos, incluindo 22 novos casos. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** Usado novamente override temporário na porta 15432 devido à reserva da porta 55439 pelo Windows. O mapeamento temporário foi removido e o serviço devolvido ao estado inicial sem porta publicada. Configuração versionada preservada. Sem atualização parcial, desativação ou detecção de edições concorrentes por versão. Sem migrations, commits ou pushes.

### 08/12/2026 — Desativação de salas

**Ferramenta:** Codex.

**Categoria:** Implementação / Testes / Documentação.

**Objetivo e contribuição:** Implementação de `PATCH /rooms/{room_id}/deactivate` exclusivo para administradores, com desativação persistida, repetição segura e preservação de reservas. Inclusão de testes HTTP e de serviço, conclusão das tarefas da Fase 04 e registro do contrato e trade-offs na ADR-015.

**Arquivos afetados:** `backend/app/routers/room.py`, `backend/app/services/room.py`, `backend/tests/test_room_api.py`, `backend/tests/test_room_service.py`, `README.md`, `docs/tasks.md`, `docs/decisions.md` e `docs/ai-usage.md`.

**Validação:** Suíte completa executada no ambiente virtual com PostgreSQL em schemas isolados: 191 testes aprovados em 24,39 segundos, incluindo 14 novos casos. Os testes comparam todos os campos das reservas ativas e canceladas antes e depois da desativação. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** Testes executados com override temporário na porta 15432, removido após a execução, devolvendo o serviço ao estado inicial sem porta publicada. A configuração versionada foi preservada. R7 e o protocolo de concorrência com a criação de reservas permanecem pendentes. Não foram implementados reativação, migrations, commits ou pushes.

## 5. Modelo de registro

### DD/MM/AAAA — Título da atividade

**Ferramenta:** Nome da ferramenta utilizada.

**Categoria:** Planejamento / Implementação / Revisão / Testes / Documentação.

**Objetivo:** Descrição da atividade realizada.

**Contribuição:** Descrição objetiva da participação da ferramenta.

**Arquivos afetados:** Arquivos criados ou modificados.

**Validação:** Revisões, alterações e testes efetivamente realizados.

**Observações:** Limitações ou decisões relevantes, quando aplicável.

## 6. Responsabilidades

A responsabilidade pelas decisões técnicas, validação das alterações e entrega final permanece com a desenvolvedora.

As ferramentas de inteligência artificial atuam como recursos auxiliares no processo de desenvolvimento.

## 7. Transparência

O README principal deverá apresentar um resumo da utilização de inteligência artificial e referenciar este documento para consulta das contribuições detalhadas.
