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
| Claude Code | Implementação e refatoração do frontend (modais de salas, redesign das telas, painel de controle de usuários), revisão final de conformidade com os requisitos e documentação. |

As contribuições efetivas de cada ferramenta estão detalhadas no histórico abaixo.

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

### 08/12/2026 — Proposta para criação de reservas

**Ferramenta:** Codex.

**Categoria:** Planejamento / Revisão / Documentação.

**Contribuição:** Revisão dos requisitos, arquitetura, propostas de persistência e implementação existente após o commit `451db58`. Elaboração da ADR-016 como proposta de contrato HTTP, tratamento temporal, migration, bloqueios e cenários de teste de criação de reservas. Consulta à documentação oficial do PostgreSQL 16 para intervalos, isolamento e referência temporal.

**Arquivos afetados:** `docs/decisions.md` e `docs/ai-usage.md`.

**Validação e limitações:** Revisão documental e `git diff --check`; nenhum teste de código foi executado nesta etapa. Nenhuma implementação, migration ou alteração do banco foi realizada. A proposta aguarda aprovação por envolver decisões arquiteturais significativas, conforme o fluxo do `AGENTS.md`.

### 08/12/2026 — Criação de reservas e concorrência PostgreSQL

**Ferramenta:** Codex.

**Categoria:** Implementação / Revisão / Testes / Documentação.

**Objetivo e contribuição:** Implementação da ADR-016 após autorização da desenvolvedora. Criação de schemas, serviço e `POST /reservations`, com responsável derivado da autenticação, validações temporais e regras R1, R2, R3, R4, R5 e R7. Criação da migration 0003 com `btree_gist`, exclusion constraint e índice parcial. Configuração explícita de READ COMMITTED e bloqueios na ordem usuário → sala; ajuste da desativação para bloquear e reler o registro. Referência temporal com `clock_timestamp()` após a espera, rollback e tratamento específico de conflitos/falhas temporárias.

**Arquivos afetados:** `backend/app/schemas/reservation.py`, `backend/app/services/reservation.py`, `backend/app/routers/reservation.py`, `backend/app/main.py`, `backend/app/models/reservation.py`, `backend/app/services/room.py`, `backend/app/db/session.py`, `backend/alembic/versions/20261208_0003_reservation_concurrency.py`, os quatro arquivos `backend/tests/test_reservation_*.py`, `README.md`, `docs/architecture.md`, `docs/database.md`, `docs/decisions.md`, `docs/tasks.md` e este registro.

**Validação:** Execução inicial direcionada com 62 testes aprovados; execução direcionada de banco/HTTP/concorrência com 28 aprovados; suíte completa com 242 aprovados. Após reforçar a rejeição de timestamps numéricos enviados como texto, nova execução completa: **243 testes aprovados em 38,06 segundos**, incluindo 52 novos casos. Oito casos usam conexões PostgreSQL independentes, eventos e observação de bloqueios reais, cobrindo R1 por serviço e inserções diretas, R5 em salas diferentes, R7 nas duas ordens, releitura de cache antigo, avanço do relógio durante espera e timeout real. Testados upgrade/downgrade, preservação da extensão compartilhada, recusa de dados sobrepostos preexistentes e consistência com o metadata. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** Testes em schemas isolados, com override temporário na porta 15432 devido à restrição local já documentada. O mapeamento foi removido e o serviço devolvido ao estado inicial sem porta publicada. A extensão compartilhada `btree_gist` permanece em `public`, conforme a política da migration; a revisão 0003 não foi aplicada ao schema de uso da aplicação. Não foram provocados todos os tipos de falha transitória tratados pelo código. Os limites de espera em produção são os configurados no PostgreSQL. Listagem, cancelamento, R6 e disponibilidade não foram implementados neste incremento. Nenhum commit ou push realizado.

### 08/12/2026 — Listagem de reservas e mensagens de validação

**Ferramenta:** Codex.

**Categoria:** Implementação / Revisão / Testes / Documentação.

**Objetivo e contribuição:** Atendimento à solicitação de melhorar o texto visível nos erros de datas e avançar para a listagem. Mensagens específicas em português para formato inválido e fuso ausente, com exemplo e sem prefixo genérico de validação. Implementação de `GET /reservations`, página com metadados e isolamento de itens/total por usuário; filtros administrativos por sala, usuário e datas do calendário de negócio. Definição do contrato e trade-offs na ADR-017.

**Arquivos afetados neste incremento:** `backend/app/schemas/reservation.py`, `backend/app/services/reservation.py`, `backend/app/routers/reservation.py`, `backend/tests/test_reservation_api.py`, `README.md`, `docs/tasks.md`, `docs/decisions.md` e este registro. As alterações anteriores ainda presentes na árvore de trabalho foram preservadas, inclusive a edição paralela do comentário inicial da migration 0002.

**Validação:** Testes direcionados de schemas e HTTP: 78 aprovados. Após incluir a verificação de rebaixamento de papel, suíte completa com PostgreSQL em schemas isolados: **281 testes aprovados em 39,92 segundos**, incluindo 38 novos casos. Cobertura de mensagens retornadas no HTTP, dados de outros usuários e total, lista vazia, ordenação com empate, paginação, filtros combinados e separados, fronteiras de dia e interseção, autenticação, parâmetros inválidos e papel atual com o mesmo token. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** Porta temporária 15432 removida após os testes, devolvendo o serviço ao estado inicial sem porta publicada. Nenhuma alteração adicional de migration ou do isolamento transacional. Contagem e itens são lidos por consultas separadas, podendo refletir instantes diferentes sob escritas concorrentes. A API fornece as mensagens; uma futura interface poderá apresentá-las ou adaptá-las. Cancelamento, R6 e disponibilidade seguem pendentes. Sem commit ou push.

### 08/12/2026 — Cancelamento de reservas e R6

**Ferramenta:** Codex.

**Categoria:** Implementação / Revisão / Testes / Documentação.

**Objetivo e contribuição:** Implementação de `PATCH /reservations/{reservation_id}/cancel` para proprietário ou administrador, com antecedência mínima inclusiva de uma hora e auditoria persistida. Serviço com bloqueios na ordem solicitante → sala → reserva, releitura, referência temporal após espera, rollback e tratamento de falhas temporárias. Resposta de cancelamento específica com `cancelled_at` e `cancelled_by`, preservando o contrato de criação/listagem. Repetição autorizada preserva a auditoria original. Registro do contrato e trade-offs na ADR-018 e atualização do progresso das regras R1 a R7.

**Arquivos afetados:** `backend/app/services/reservation.py`, `backend/app/routers/reservation.py`, `backend/app/schemas/reservation.py`, `backend/tests/test_reservation_api.py`, `backend/tests/test_reservation_concurrency.py`, `backend/tests/test_reservation_cancellation.py`, `README.md`, `docs/architecture.md`, `docs/database.md`, `docs/decisions.md`, `docs/tasks.md` e este registro.

**Validação:** Execução direcionada com 95 testes aprovados. Após acrescentar os casos de cache e falha de gravação da auditoria, suíte completa com PostgreSQL em schemas isolados: **314 testes aprovados em 45,52 segundos**, incluindo 33 novos casos. Verificados os dois papéis, reserva alheia, sala inativa, horário passado/início/menos de uma hora, limite exato ±1 microssegundo, offsets, repetição sem sobrescrever auditoria, histórico, liberação de cota/intervalo, credenciais, IDs e OpenAPI. Testes com conexões independentes verificam canceladores simultâneos, cancelamento/criação nas duas ordens, prazo cruzado durante espera real, timeout, cache antigo e rollback sem auditoria parcial por violação de constraint. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** Override temporário na porta 15432 removido após os testes, restaurando o serviço ao estado inicial sem porta publicada. Nenhuma nova migration ou aplicação de revisão ao schema de uso da API. Os limites operacionais de espera seguem a configuração do PostgreSQL; não foram provocados todos os SQLSTATE transitórios tratados. Disponibilidade e as revisões finais de qualidade/execução permanecem pendentes. Sem commit ou push.

### 08/12/2026 — Resolução de conflitos de stash na branch dev

**Ferramenta:** Codex.

**Categoria:** Revisão / Resolução de conflitos / Testes / Documentação.

**Objetivo e contribuição:** Resolução dos 11 arquivos em conflito após aplicação do stash de `main` (base `22181f3`) sobre `dev` ainda em `451db58`. Comparação por hashes comprovou que os cinco arquivos de código presentes no diretório de trabalho eram idênticos à versão do stash e preservavam o cancelamento. Esses arquivos foram apenas adicionados ao índice, sem sobrescrita. Recuperadas do commit 22181f3 sete dependências ausentes da criação/listagem: registro do router, isolamento, modelo, bloqueio de desativação, migration 0003 e testes de schemas/banco. A documentação completa do stash foi selecionada após comprovar que o lado dev correspondia ao HEAD anterior, sem alterações próprias adicionais. Incluído o teste de cancelamento que permanecia não rastreado.

**Validação:** Código preparado no índice comparado com o stash sem diferenças nos arquivos de aplicação, testes de reservas recuperados e migration 0003. `git ls-files -u` vazio, ausência de marcadores de conflito e `git diff --cached --check` sem erros. Suíte completa no PostgreSQL: **314 testes aprovados em 44,30 segundos**.

**Observações:** A revisão automática rejeitou a primeira tentativa de restauração em lote por risco de perda do cancelamento; a ação não foi executada. Após as verificações de equivalência, a resolução foi feita em grupos específicos, preservando o código atual. HEAD de dev e stash mantidos nos mesmos hashes; nenhuma branch foi movida, nenhum stash foi removido e nenhum commit ou push foi realizado. Override temporário de testes na porta 15432 removido ao final, preservando a configuração versionada e os dados.

### 08/12/2026 — Resolução após sincronização de dev com main

**Ferramenta:** Codex.

**Categoria:** Resolução de conflitos / Revisão / Testes / Documentação.

**Contribuição:** Após a desenvolvedora sincronizar `dev` com `origin/main` em `22181f3`, resolução dos 11 conflitos da reaplicação do stash. Preservadas a base já integrada de criação/listagem e as alterações de cancelamento, incluindo suas exceções específicas. Removidos os marcadores e duas repetições exatas dos registros de validação no backlog, comparando cada resultado com a versão completa preservada no stash. O teste de cancelamento já preparado no índice foi mantido.

**Validação:** Suíte completa com PostgreSQL em schemas isolados: **314 testes aprovados em 49,54 segundos**. `git ls-files -u` vazio, ausência de marcadores e `git diff --cached --check` sem erros. O diff preparado corresponde ao cancelamento sobre a base de reservas já integrada.

**Observações:** Nenhum commit, push, remoção de stash ou mudança de branch/HEAD foi realizado. Alterações preparadas no índice para revisão e commit da desenvolvedora. Porta temporária 15432 removida após os testes, preservando o estado anterior do serviço e os dados.

### 08/12/2026 — Disponibilidade por sala e data

**Ferramenta:** Codex.

**Categoria:** Implementação / Revisão / Testes / Documentação.

**Objetivo e contribuição:** Implementação de `GET /rooms/{room_id}/availability?date=AAAA-MM-DD` para usuários autenticados, com reservas ativas e status da sala lidos em um único snapshot. Cálculo de lacunas entre 07h e 20h locais, ignorando canceladas e preservando privacidade. Definição do retorno de salas inativas como status explícito e lista vazia, consulta de calendário sem recorte pelo relógio atual e intervalos em UTC. Validação da data com mensagem em português e exemplo. Conferidas e preservadas as mensagens amigáveis já existentes na criação de reservas, conforme comentário da desenvolvedora. Registro do contrato e trade-offs na ADR-019 e conclusão da Fase 06.

**Arquivos afetados:** `backend/app/routers/room.py`, `backend/app/schemas/availability.py`, `backend/app/services/availability.py`, `backend/tests/test_availability.py`, `README.md`, `docs/tasks.md`, `docs/architecture.md`, `docs/database.md`, `docs/decisions.md` e este registro.

**Validação:** Na primeira tentativa, os dez testes do cálculo passaram e a integração falhou na preparação por PostgreSQL indisponível, pois o Docker Desktop estava desligado. Após iniciar o Docker e o mapeamento temporário, os 35 testes iniciais passaram. Acrescentado ciclo HTTP completo de criação/cancelamento/desativação: suíte completa com **350 testes aprovados em 51,39 segundos**. Após substituir a verificação da forma da consulta por um teste comportamental de snapshot com alteração real em conexão independente, nova execução do arquivo final de disponibilidade: **36 testes aprovados em 5,08 segundos**. Cobertura de lacunas e limites, adjacência, recorte, períodos fora de ordem/sobrepostos, intervalos curtos, privacidade, canceladas, outras salas/dias, salas inativas, credenciais, IDs/datas extremos e inválidos, mensagens, UTC/fuso, snapshot concorrente e OpenAPI. `git diff --check` sem erros de whitespace.

**Limitações e ambiente:** Nenhuma nova migration, dependência, cache ou bloqueio de escrita. A disponibilidade é informativa, sem garantia de manter um período livre até a criação. O Docker Desktop foi iniciado para os testes e permanece disponível; o mapeamento temporário na porta 15432 foi removido ao final, restaurando o serviço sem porta publicada e preservando o volume de dados. A revisão final de qualidade, documentação e execução do ambiente continua pendente. Sem commit ou push.

### 08/12/2026 — Revisão final de qualidade, segurança e execução

**Ferramenta:** Codex.

**Categoria:** Revisão / Correções / Infraestrutura / Testes / Documentação.

**Contribuição:** Revisão dos endpoints, schemas, autenticação, transações, histórico, integridade e execução após o commit 78babe8. Correção do eco de dados de entrada/contexto em 422, tradução de mensagens comuns e publicação do formato seguro no OpenAPI. Tratamento genérico de erros internos/banco, preservando status de negócio e cabeçalhos; middleware de contenção evita propagar mensagens inesperadas ao servidor. Validação de identificador JWT no limite INTEGER antes de consulta. Ocultação da URL em configurações, limites de conexão/bloqueio, testes permanentes de login e regressões de segurança. Adição da imagem/API ao Compose com usuário sem root, migrations na inicialização, health checks e portas configuráveis. URL compartilhada por API/Alembic com overrides de host/porta sem reconstruir credenciais. Atualizados README, arquitetura, banco, decisões 020/021 e backlog de revisão/entrega.

**Arquivos afetados:** `.env.example`, `.gitignore`, `docker-compose.yml`, `backend/Dockerfile`, `backend/.dockerignore`, `backend/alembic/env.py`, `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/security.py`, `backend/app/core/errors.py`, `backend/app/db/session.py`, routers de salas/reservas, `backend/app/schemas/error.py`, `backend/tests/test_api_errors.py`, `backend/tests/test_auth_schemas.py`, testes de configuração/segurança e README/documentos de arquitetura, banco, decisões e tarefas. O `.env` local recebeu apenas API_PORT=8001 e permanece ignorado pelo Git.

**Validação:** 63 testes direcionados passaram inicialmente. Suíte completa com PostgreSQL: 380 aprovados em 48,97 segundos. Após fortalecer a contenção de falhas inesperadas, nova execução completa: **380 testes aprovados em 54,68 segundos**, incluindo 30 casos novos. `pip check` passou no host e na imagem construída a partir das dependências existentes. Build e inicialização pelo Compose concluídos; API/banco saudáveis, UID 10001, revisão 0003 (head), `alembic check` sem diferenças, READ COMMITTED, America/Fortaleza e lock_timeout de 5s confirmados no container. Revisadas três FKs NO ACTION e quatro índices de reservas; planos diagnósticos comprovaram caminhos indexados sem benchmark de carga. Histórico incremental revisado; somente .env.example entre arquivos de ambiente versionados; `git diff --check` sem erros.

**Teste HTTP real:** Cadastro/login, criação de sala/reserva, listagem, disponibilidade, cancelamento, desativação e redação de erros verificados contra a API Docker. Criadas duas contas, sala e reserva temporárias com identificador UUID; removidos exclusivamente esses registros ao final e verificada a limpeza. Após a atualização final da imagem, revalidados raiz, Swagger, OpenAPI, validação redigida, JSON malformado e 404 em português. Nenhuma senha ou token real foi impresso nos resultados.

**Efeitos e limitações:** Porta padrão do PostgreSQL 55439 voltou a estar disponível e foi restaurada sem override temporário. Como 8000 estava ocupada, o serviço existente foi preservado e a API local foi configurada em 8001. O backend aplicou as migrations existentes ao schema de uso da API, confirmado em 0003; nenhuma migration de versão foi criada ou reescrita. Dependências e versões existentes foram preservadas. API e banco permanecem em execução para a desenvolvedora. A revisão não representa pentest, auditoria externa de vulnerabilidades ou teste de carga. Replicação de APIs exige coordenação separada de migrations. O backend está preparado para revisão humana e commit; nenhum commit, push ou publicação foi realizado pela IA.

### 08/12/2026 — Organização dos arquivos temporários do Pytest

**Ferramenta:** Codex.

**Categoria:** Organização / Configuração de testes / Documentação.

**Contribuição:** A pedido da desenvolvedora, centralização das doze pastas `.pytest*` do backend em `backend/.pytest/`, sem exclusão de conteúdo. Temporários antigos e o cache anterior foram preservados em `previous/`. Configurado cache ativo em `cache/` e base de fixtures em `tmp/`, com caminho calculado pela raiz do Pytest para funcionar tanto dentro do backend quanto na raiz do monorepo. Overrides explícitos de `--basetemp` continuam sendo respeitados. A pasta foi incluída no `.gitignore` e o uso documentado no README. O frontend criado pela desenvolvedora não foi alterado.

**Arquivos afetados:** `.gitignore`, `backend/pytest.ini`, `backend/tests/conftest.py`, `README.md` e este registro. Somente diretórios de artefatos locais foram movidos, após verificar origens e destinos absolutos dentro do backend, ausência de sobrescrita e ausência de redirecionamentos nas origens.

**Validação:** Dezessete testes de configuração e da fixture de diretório temporário passaram executando de cada diretório. As primeiras execuções identificaram permissão de gravação negada no cache antigo; ele foi preservado junto aos históricos e o Pytest criou cache novo. Nas duas execuções finais, **17 testes passaram sem avisos** (0,60 s pelo backend e 0,29 s pela raiz). Conferidos diretório único `.pytest` no backend, exclusão do Git e `git diff --check`. Não foi necessário executar novamente a suíte PostgreSQL completa para esta alteração de organização.

**Observações:** O conteúdo de `previous/` não participa das execuções; `tmp/` é descartável e pode ser limpo pelo próprio Pytest. Nenhum arquivo do frontend, dado de negócio, migration ou permissão de arquivo foi alterado. Sem commit ou push.

### 08/12/2026 — Mockup inicial do frontend

**Ferramenta:** Codex.

**Categoria:** Implementação / Documentação / Validação de compilação.

**Contribuição:** Criação da prévia visual de login e cadastro no frontend existente, com identidade verde, ilustração SVG de sala de reunião, estilos responsivos, campos identificados por labels, alternância entre formulários e controle de visibilidade da senha. O envio apenas exibe uma mensagem informando que se trata de uma prévia. Fontes do sistema dispensam downloads externos. Nenhuma dependência foi adicionada.

**Arquivos afetados:** `frontend/app/page.tsx`, `frontend/app/layout.tsx`, `frontend/app/globals.css`, `frontend/app/icon.svg`, `frontend/components/auth-preview.tsx`, `frontend/README.md`, `README.md`, `docs/tasks.md` e este registro.

**Validação:** `npm.cmd run build` concluído com sucesso, incluindo compilação TypeScript e geração estática. Servidor de desenvolvimento iniciado e resposta HTTP 200 confirmada. A ferramenta de navegador ficou indisponível; inspeção visual e interações no navegador permanecem pendentes. Testes do backend e lint não foram executados neste incremento.

**Limitações:** Sem chamadas à API, criação real de contas ou persistência de sessões. Nenhum commit, push ou publicação foi realizado.

### 08/12/2026 — Área de trabalho e calendário demonstrativo

**Ferramenta:** Codex.

**Categoria:** Implementação / Documentação / Validação.

**Contribuição:** Após aprovação da identidade visual do login, criação da rota `/agenda` no frontend existente. Interface com navegação entre agenda, salas e minhas reservas; calendário mensal, semanal e diário; mudança de período, botão Hoje e seleção de sala/data; painel do dia e próximos encontros; modal nativo de nova reserva com fechamento por Escape. Link explícito de exploração no login. Estilos adaptativos mantêm a paleta verde e usam rolagem horizontal no calendário em telas estreitas. Dados fictícios são identificados em todas as telas; não há autenticação simulada nem envio de reservas.

**Decisões e limites:** Calendário implementado com recursos nativos de Date e React, sem adicionar dependências, suficiente para esta prévia. Funções de datas foram separadas da apresentação. A inicialização no cliente usa o fuso de negócio America/Fortaleza, evitando divergência entre o HTML estático e a data local. Detalhes de reservas de terceiros não são exibidos. Não foram importadas categorias de setores da imagem, pois não pertencem aos requisitos. Visões de dia/semana listam eventos por dia, sem posicionamento proporcional em uma grade de horas. Na integração, ocupação de terceiros deverá ser derivada do contrato de disponibilidade, sem pressupor acesso a reservas privadas. CRUD administrativo, cancelamento e disponibilidade real continuam pendentes.

**Arquivos afetados:** `frontend/app/agenda/page.tsx`, `frontend/app/agenda/workspace.css`, `frontend/components/workspace-preview.tsx`, `frontend/lib/calendar.ts`, `frontend/components/auth-preview.tsx`, `frontend/app/globals.css`, README principal/do frontend, backlog e este registro.

**Validação:** `npm.cmd run build` passou com TypeScript e geração estática da rota. Verificações executadas com assert do Node cobriram fevereiro bissexto, semanas completas de segunda a domingo, meses com quatro/seis linhas, navegação a partir de 31 de janeiro, viradas de ano e visões diária/semanal. `/agenda` retornou HTTP 200 no servidor de desenvolvimento já em execução. `git diff --check` sem erros. Revisão visual/interações pelo navegador pendentes: a ferramenta reportou host indisponível. Sem execução de lint ou testes do backend, que não foi alterado. Nenhuma dependência, commit, push ou publicação.

### 08/12/2026 — Rotas de login e cadastro

**Ferramenta:** Codex.

**Contribuição:** Separação das telas aprovadas em `/login` e `/cadastro`, com títulos específicos e links de navegação. O componente visual existente é compartilhado, preservando a identidade do mockup e os recursos de campos e visibilidade de senha.

**Arquivos afetados:** `frontend/app/login/page.tsx`, `frontend/app/cadastro/page.tsx`, `frontend/components/auth-preview.tsx`, `frontend/app/globals.css`, `frontend/README.md` e este registro.

**Validação:** Build de produção executado com sucesso, incluindo TypeScript e geração das duas rotas. A integração real com a API não foi implementada neste ponto: a proposta de sessão com cookie HttpOnly foi apresentada para aprovação arquitetural conforme AGENTS.md. Os formulários continuam identificados como prévia. Sem mudança no backend, dependências, commit ou push.

### 08/12/2026 — Descarte dos mockups de autenticação

**Ferramenta:** Codex.

**Contribuição:** A pedido explícito da desenvolvedora, remoção do componente `auth-preview.tsx`, das páginas `/login` e `/cadastro` e dos estilos exclusivos dessas telas. Preservados os estilos compartilhados pela agenda. A raiz passa a encaminhar para `/agenda`; removido o link que sugeria um login disponível. READMEs e backlog corrigidos para distinguir a autenticação implementada no backend da prévia demonstrativa restante no frontend.

**Validação:** `npm.cmd run build` executado com sucesso, incluindo TypeScript e geração das rotas restantes. Nenhuma integração de autenticação, sessão ou mudança no backend foi implementada. Os registros históricos anteriores foram preservados. Sem commit ou push.

### 08/12/2026 — Correção da interpretação e autenticação funcional no frontend

**Ferramenta:** Codex.

**Contribuição:** Após a desenvolvedora esclarecer que queria as telas implementadas, correção da remoção anterior. Login restaurado na raiz e em `/login`; cadastro em `/cadastro`, com o visual aprovado, campos identificados, mostrar senha, validação, carregamento, erros e confirmação de cadastro real. Criadas rotas Next.js para cadastro/login/logout, com cookie HttpOnly e proteção de origem. Agenda verifica o usuário no backend e apresenta perfil real e saída. Salas e reservas continuam explicitamente demonstrativas. A ADR-022 e os documentos de execução foram atualizados.

**Arquivos afetados:** Páginas principal/login/cadastro/agenda, `frontend/components/auth-form.tsx`, `frontend/components/workspace-preview.tsx`, estilos globais/agenda, `frontend/app/api/auth/[action]/route.ts`, `frontend/lib/auth-server.ts`, `frontend/.env.example`, `frontend/.gitignore` (exceção apenas para o exemplo), READMEs e documentos de arquitetura, decisões, tarefas e uso de IA. Nenhum código do backend ou dependência foi alterado.

**Validação:** Build final de produção passou, incluindo TypeScript e geração das rotas. Verificações HTTP contra Next.js e FastAPI reais: **14 verificações aprovadas**, cobrindo páginas, origem indevida, JSON malformado, validação 422, cadastro 201, e-mail duplicado 409, senha incorreta 401, preservação de espaços na senha, e-mail normalizado, cookie HttpOnly/SameSite/expiração, ausência de token no JSON, no-store, dados autenticados transmitidos à agenda, logout e bloqueio sem sessão. As primeiras verificações corrigiram a origem externa normalizada pelo Next.js e duas suposições do script de validação (capitalização do cabeçalho e conteúdo renderizado apenas no cliente). Todas as contas temporárias, identificadas por e-mail aleatório exclusivo, foram removidas ao final, preservando os demais registros. `git diff --check` verificado. Inspeção visual pelo navegador permanece pendente pela indisponibilidade já observada da ferramenta. Lint e suíte completa do backend não foram executados neste incremento.

**Limitações:** Sessão usa o JWT existente, sem refresh ou revogação no backend. Produção exige HTTPS para cookie Secure. API_BASE_URL é exclusiva do servidor e tem padrão local 8001. Servidor de desenvolvimento existente preservado para acesso da desenvolvedora. Sem commit, push ou publicação.

### 08/12/2026 — Responsividade de login e cadastro em tela inteira

**Ferramenta:** Codex.

**Contribuição:** Correção dos estilos compartilhados de login e cadastro para ocupar toda a largura e no mínimo a altura dinâmica da janela. Removidos largura máxima de 1400px, margens/padding externos, moldura arredondada e altura mínima fixa específica de monitores grandes. Mantidos limites de leitura no conteúdo interno. Colunas com minmax(0, …), espaçamentos adaptativos, formulário até 420px e ilustração com tamanho limitado. Em telas estreitas, os painéis ficam empilhados sem bordas externas; em janelas baixas, a decoração é reduzida. Conteúdo e mensagens continuam podendo gerar rolagem vertical, sem corte de campos ou uso de overflow:hidden na página.

**Arquivos afetados:** `frontend/app/globals.css`, `frontend/README.md` e este registro. Autenticação e agenda preservadas.

**Validação:** `npm.cmd run build` passou, incluindo TypeScript e compilação dos estilos. `git diff --check` sem erros. Revisão visual em múltiplas dimensões permanece pendente, pois o acesso ao navegador estava indisponível nesta sessão. Não foram executados lint, testes do backend ou novos testes de autenticação para esta alteração de CSS. Sem commit ou push.

### 08/12/2026 — Salas e calendário com disponibilidade real

**Ferramenta:** Codex.

**Contribuição:** Próxima etapa do frontend: substituição da área de trabalho demonstrativa por consulta real de salas e disponibilidade, mantendo identidade visual e autenticação. Rotas de leitura Next.js reutilizam o JWT HttpOnly para consultar o FastAPI. Calendário mensal/semanal/diário com seleção, limite de quatro leituras concorrentes, cancelamento de consultas antigas e distinção entre carregamento/erro/ocupação. Estados de sala vazia/inativa e atualização manual. Períodos ocupados derivados da disponibilidade, sem informações privadas. Removidos dados fictícios e ações de reserva que não persistiam. Criação/cancelamento e listagem de reservas ficam para outra etapa.

**Arquivos afetados:** `frontend/components/workspace.tsx` (substitui `workspace-preview.tsx`), página e CSS da agenda, rotas `frontend/app/api/rooms/`, `frontend/lib/room-proxy.ts`, `frontend/lib/api-client.ts`, `frontend/lib/availability.ts`, READMEs e documentação de arquitetura/decisões/tarefas/IA. Sem alteração no backend ou dependências.

**Validação:** Build de produção com TypeScript passou. **11 verificações de intervalos/fuso** executadas com assert do Node: dia totalmente livre/ocupado, sala inativa, lacunas internas, extremos do expediente e ordenação de intervalos. **16 verificações HTTP** aprovadas contra Next.js/FastAPI/PostgreSQL reais: exigência de sessão, listagem com dados reais, no-store, disponibilidade antes/depois de reserva, privacidade, datas inválidas/ausentes, sala inexistente/ID inválido, inatividade e logout. Criadas conta, sala e reserva temporárias com identificador aleatório; removidas exclusivamente essas fixtures e conferida a limpeza. Revisão visual e interações pelo navegador continuam pendentes pela indisponibilidade da ferramenta; não foi executado lint nem a suíte completa do backend. `git diff --check` verificado. Sem commit ou push.

### 08/12/2026 — Formatação e legibilidade do frontend

**Ferramenta:** Codex e Prettier 3.6.2 executado via npm exec, sem adicionar dependências ao projeto.

**Contribuição:** Padronização da indentação, quebras de linha, atributos JSX, expressões e declarações CSS nos arquivos de páginas, componentes, rotas e utilitários do frontend. Configurações Next.js/ESLint/TypeScript já estavam no formato e permaneceram iguais. Alterações limitadas à apresentação do código, preservando comportamento e visual.

**Validação:** Prettier `--debug-check` executado com sucesso antes de aplicar `--write`. Build de produção passou após a formatação, incluindo TypeScript. `git diff --check` sem erros. Nenhum teste de negócio, lint, alteração de dependência, commit ou push.

### 09/12/2026 — Fluxo funcional de reservas e preparação para retomada

**Ferramenta:** Codex; Prettier temporário para preservar a formatação, sem dependências novas.

**Contribuição:** A pedido da desenvolvedora, priorização de funcionalidades para uso e commit antes dos ajustes de usabilidade. Formulário de nova reserva conectado à API; listagem paginada; confirmação de cancelamento; filtros administrativos por sala/usuário/datas. Conversão explícita para UTC−3, tratamento de regras/falhas/expiração de sessão e prevenção de envios simultâneos pela interface. Atualização de lista/disponibilidade após sucesso. Proxy autenticado compartilhado entre salas e reservas, mantendo Origin e JWT HttpOnly. Incluído `npm.cmd run test:smoke` e roteiro de retomada/validação. Nenhum código de backend ou migration alterado.

**Arquivos afetados:** Rotas `frontend/app/api/reservations/`, componentes `reservation-form.tsx` e `reservation-list.tsx`, `workspace.tsx`, CSS da agenda, rotas de salas, `lib/backend-proxy.ts` (substitui room-proxy), `lib/request-origin.ts`, `lib/reservations.ts`, `lib/api-client.ts`, `scripts/smoke-test.mjs`, `package.json` e documentação de execução/arquitetura/decisões/tarefas/IA.

**Validação:** **33 verificações HTTP de integração aprovadas** contra Next.js/FastAPI/PostgreSQL reais: sessões/CSRF, JSON inválido, criação, privacidade, listagem própria, filtros/papéis administrativos, conflitos, duração, horários passados, sala inativa, limite de três futuras, cancelamento próprio/de terceiros/admin, idempotência do cancelamento, histórico, atualização da disponibilidade, paginação e validação de parâmetros. Smoke test público passou com **5 verificações**; execução autenticada com conta temporária passou com **13 verificações**, incluída no teste de integração. Contas, salas e reservas de teste, identificadas por sufixo aleatório exclusivo, foram removidas ao final, preservando os demais dados. Build de produção passou, incluindo TypeScript. `git diff --check` verificado. Lint e suíte completa do backend não foram executados; interação visual no navegador permanece pendente.

**Limitações:** Interface administrativa de salas ainda usa o Swagger; ajustes de usabilidade e testes manuais ficam pendentes no backlog. Sem refresh/revogação de JWT ou idempotência de criação no backend. Não foi realizado commit/push; a desenvolvedora mantém o controle da revisão e do commit. Servidor local existente preservado.

### 10/12/2026 — Refatoração do modal de nova reserva

**Ferramenta:** Claude Code.

**Categoria:** Implementação, testes e documentação.

**Contribuição:** A partir da especificação da desenvolvedora: novo cabeçalho, detalhes da sala, indicador de duração, aviso de horário indisponível, linha do tempo com dados reais, orientações compactas e rodapé com Cancelar/Confirmar e carregamento. Corrigidos dois problemas encontrados na validação: o modal abria no canto superior esquerdo e um segundo Escape o fechava durante o envio. Decisões na ADR-026. Sem alteração no backend, migrations ou dependências.

**Arquivos afetados:** `frontend/components/` (`reservation-form.tsx`, `availability-timeline.tsx`, `ui/icon.tsx`, `workspace.tsx`), `frontend/lib/` (`reservations.ts`, `availability.ts`, `use-day-availability.ts`), `frontend/app/agenda/` (`page.tsx`, `reservation-dialog.css`), `frontend/styles/tokens.css`, `frontend/scripts/period-test.mjs`, `frontend/package.json` e documentação.

**Validação:** `npm run test:unit` (6 testes), `npm run test:smoke` (5 verificações públicas), `npm run build` e suíte do backend (380 testes) aprovados. Roteiro temporário no Edge headless com 41 verificações aprovadas, contra backend e PostgreSQL isolados e descartados ao final; inclui conflito concorrente, limite de reservas, envio duplicado, falha de consulta, teclado e larguras de 320 a 1280 px. O `npm run lint` continua reportando 5 erros e 1 aviso preexistentes em arquivos/trechos não relacionados.

**Integração com a branch dev:** Resolvidos os conflitos preservando as duas decisões (a do modal passou a ADR-026) e adaptando o modal a `styles/tokens.css` e `components/ui/icon.tsx`. Após a integração, o roteiro no navegador (41 verificações) e a suíte do backend (397 testes) passaram novamente.

**Observações:** Não houve teste com leitor de tela, Firefox, Safari ou dispositivo físico. A revisão humana permanece com a desenvolvedora.

### 10/12/2026 — Formatação de room-admin.tsx

**Ferramenta:** Codex.

**Contribuição:** Revisão da indentação com dois espaços e ajuste de linhas em branco em `frontend/components/room-admin.tsx`, preservando o conteúdo e a lógica existentes.

**Validação:** Comparação antes/depois confirmou alterações somente em whitespace; parser TypeScript confirmou sintaxe TSX válida; `git diff --check` sem erros. Testes funcionais não executados para esta alteração de formatação.

### 10/12/2026 — Formatação dos componentes de reservas

**Ferramenta:** Codex.

**Contribuição:** Correção da indentação com dois espaços e padronização das linhas em branco em `frontend/components/reservation-form.tsx` e `frontend/components/reservation-list.tsx`, sem alterar a lógica.

**Validação:** Comparação antes/depois confirmou somente mudanças de whitespace nos componentes; sintaxe TSX validada pelo parser TypeScript; `git diff --check` sem erros. Testes funcionais não executados para esta alteração de formatação.

### 10/12/2026 — Ajuste da largura de indentação das reservas

**Ferramenta:** Codex.

**Contribuição:** Após a desenvolvedora indicar que a formatação anterior não atendia ao esperado, alterada a indentação de dois para quatro espaços por nível em `frontend/components/reservation-form.tsx` e `frontend/components/reservation-list.tsx`, incluindo JSX e continuações.

**Validação:** Comparação confirmou somente alterações de whitespace; parser TypeScript confirmou sintaxe TSX válida; `git diff --check` sem erros. Testes funcionais não executados.

### 10/12/2026 — Comentários das reservas em português

**Ferramenta:** Codex.

**Contribuição:** Tradução dos quatro comentários de `frontend/components/reservation-form.tsx` para português. `reservation-list.tsx` foi revisado e não contém comentários a traduzir. Código e formatação preservados.

**Validação:** Comparação confirmou alterações restritas aos comentários; `git diff --check` sem erros. Testes funcionais não executados.

### 10/12/2026 — Indentação dos arquivos da barra lateral

**Ferramenta:** Codex.

**Contribuição:** Padronização da indentação em quatro espaços por nível em `frontend/components/workspace.tsx` e `frontend/app/agenda/workspace.css`. Preservados o código, os comentários e as regras CSS.

**Validação:** Comparação antes/depois confirmou alterações restritas ao espaçamento inicial das linhas; sintaxe TSX validada pelo parser TypeScript; `git diff --check` sem erros. Testes funcionais não executados para esta alteração de formatação.

### 10/12/2026 — Refatoração do modal de cadastro de salas e menu de conta

**Ferramenta:** Claude Code.

**Categoria:** Implementação.

**Objetivo:** Alinhar visual e funcionalmente o modal de cadastro/edição de salas (`RoomForm`) ao padrão já estabelecido pelo modal de nova reserva, e mover o indicador de perfil do usuário da base da barra lateral para um menu suspenso no canto superior direito.

**Contribuição:** Reestruturado `frontend/components/room-admin.tsx` reaproveitando as classes `booking-header`/`booking-body`/`booking-footer` já existentes em `reservation-dialog.css`; adicionados erros por campo (nome, capacidade, localização) espelhando as validações já aplicadas pelo backend (`RoomCreate`), cartão informativo de disponibilidade inicial e botão de cadastro desabilitado enquanto o formulário estiver incompleto. Adicionados os ícones `door`, `mapPin`, `plus`, `chevronDown` e `logout` em `frontend/components/ui/icon.tsx`. Criado o componente `AccountMenu` em `frontend/components/workspace.tsx`, substituindo o bloco `preview-profile` da barra lateral e o antigo botão "Sair da conta" por um menu suspenso (avatar, nome, cargo e "Sair do sistema"), com fechamento ao clicar fora ou pressionar Esc.

**Arquivos afetados:** `frontend/components/room-admin.tsx`, `frontend/components/ui/icon.tsx`, `frontend/app/agenda/reservation-dialog.css`, `frontend/components/workspace.tsx`, `frontend/app/agenda/workspace.css`.

**Validação:** `tsc --noEmit` sem erros; `eslint` nos arquivos alterados sem erros novos (comparado contra o estado anterior via `git stash`); `npm run test:unit` com 6/6 testes passando. Teste de smoke (`npm run test:smoke`) não executado, pois exige o stack completo via Docker.

**Observações:** Por decisão da desenvolvedora, o item "Meu perfil" foi omitido do menu de conta por não existir ainda uma tela de perfil no projeto. Não houve verificação visual no navegador nesta sessão.

### 10/12/2026 — Redesign geral das telas

**Ferramenta:** Claude (Anthropic).

**Categoria:** Planejamento / Implementação / Revisão / Documentação.

**Objetivo:** Modernizar a interface, reduzir o predomínio do verde e dar significado às cores, preservando funcionalidades, regras de negócio, estrutura dos modais e menu de conta.

**Contribuição:** Proposta visual e plano aprovados pela desenvolvedora antes da implementação, com a barra lateral mantida em verde. Atualizados os tokens; criados `styles/components.css`, `DayBar`, `RoomList` e `UpcomingReservations`; redesenhadas Agenda, Salas, Reservas, login e cadastro; adicionada a função `statusAt` com teste unitário (ADR-027).

**Arquivos afetados:** `frontend/styles/tokens.css`, `frontend/styles/components.css`, `frontend/app/globals.css`, `frontend/app/agenda/workspace.css`, `frontend/components/workspace.tsx`, `frontend/components/reservation-list.tsx`, `frontend/components/auth-form.tsx`, `frontend/components/room-list.tsx`, `frontend/components/upcoming-reservations.tsx`, `frontend/components/day-bar.tsx`, `frontend/components/ui/icon.tsx`, `frontend/lib/availability.ts`, `frontend/scripts/period-test.mjs`, `frontend/README.md`, `docs/decisions.md`, `docs/ai-usage.md`.

**Validação:** `tsc --noEmit` sem erros; `npm run test:unit` com 7/7; `next build` concluído; `eslint` com os mesmos 5 erros e 1 aviso que já existiam; `test:smoke` com as 5 verificações públicas aprovadas. Verificação visual em navegador (1440, 1024 e 390 px) com uma API simulada; os cinco modais mantiveram dimensões, fontes, raios e espaçamentos, e o menu de conta manteve a posição na largura de 1440 px.

**Observações:** Não houve teste com o backend real nem login real. Os testes do backend não foram executados, pois nenhum arquivo do backend mudou.

### 11/12/2026 — Painel de Controle de usuários (sidebar recolhível e filtro por nome)

**Ferramenta:** Claude Code.

**Categoria:** Implementação / Documentação.

**Objetivo:** Tornar a barra lateral recolhível, filtrar a lista de reservas por nome de usuário em vez de ID, e adicionar um Painel de Controle administrativo para listar usuários e alterar seus perfis (`user`/`admin`). Funcionalidade solicitada pela desenvolvedora, fora do escopo original de `docs/requirements.md`.

**Contribuição:** No front-end, adicionado estado `sidebarCollapsed` (persistido em `localStorage`) e botão de alternância no padrão visual já existente (`btn btn-outline btn-icon`); o filtro "ID do usuário" de `ReservationList` foi trocado por um `<select>` com os nomes vindos de `/api/users`. Identificada e corrigida a ausência da rota de proxy `frontend/app/api/users/route.ts` (o front-end já tentava consumi-la, mas ela nunca existira, então a resolução de nomes sempre falhava silenciosamente) e constatado que o container Docker do backend estava rodando uma imagem desatualizada, sem o roteador de usuários; resolvido com `docker compose up -d --build backend`. Para o Painel de Controle, criado `frontend/components/admin-panel.tsx` (tabela com busca por nome/e-mail e filtro de perfil, ambos client-side, seguindo o padrão já usado em `RoomList`) e a rota de proxy `frontend/app/api/users/[id]/role/route.ts`, reaproveitando integralmente os endpoints `GET /users` e `PATCH /users/{id}/role` já existentes no backend (nenhuma alteração no backend foi necessária). A pedido da desenvolvedora, a funcionalidade de redefinição de senha pelo administrador foi removida do escopo por violar KISS/YAGNI, evitando a necessidade de uma migration adicional (`password_changed_at`) que só existiria para sustentar essa funcionalidade.

**Arquivos afetados:** `frontend/components/workspace.tsx`, `frontend/components/reservation-list.tsx`, `frontend/components/admin-panel.tsx` (novo), `frontend/components/ui/icon.tsx`, `frontend/app/agenda/workspace.css`, `frontend/app/api/users/route.ts` (novo), `frontend/app/api/users/[id]/role/route.ts` (novo), `docs/ai-usage.md`.

**Validação:** `tsc --noEmit` sem erros; `eslint` nos arquivos alterados com os mesmos 4 erros pré-existentes no projeto (confirmado via `git stash`, nenhum novo introduzido); `npm run test:unit` com 7/7. Confirmado por teste manual da desenvolvedora que a resolução de nomes na tela de Reservas voltou a funcionar após o rebuild do container. O Painel de Controle em si (listagem, busca, filtro e troca de perfil) ainda não foi verificado visualmente no navegador nesta sessão.

**Observações:** Não há teste automatizado novo no backend, pois nenhum endpoint novo foi criado ali — a listagem e a troca de perfil já eram cobertas por `backend/tests/test_user_api.py`.

### 11/12/2026 — Revisão de conformidade com o desafio e explicação da R1

**Ferramenta:** Claude Code.

**Categoria:** Revisão / Documentação.

**Objetivo:** Comparar o PDF do desafio com o código e a documentação, explicar no README a estratégia de concorrência da R1 em linguagem simples e corrigir informações desatualizadas.

**Contribuição:** Revisão dos requisitos funcionais, das regras R1 a R7 e dos requisitos técnicos contra routers, serviços, schemas, models, migrations e testes. Nenhuma divergência foi encontrada na lógica de negócio. A desenvolvedora pediu que esta etapa cobrisse apenas a explicação da R1 e a atualização de informações desatualizadas. Adicionada ao README a seção "Concorrência da R1", com base na exclusion constraint `ex_reservations_no_overlap` da migration `0003`, no tratamento do erro em `create_reservation` e nos testes de concorrência existentes. Atualizados o total de testes (380 → 397) e as menções à interface administrativa de salas como pendente, que já havia sido entregue no frontend. Atualizada a descrição do Claude Code na tabela de ferramentas. Entradas históricas deste registro e de `docs/tasks.md`/`docs/decisions.md` foram preservadas.

**Arquivos afetados:** `README.md`, `frontend/README.md`, `docs/architecture.md`, `docs/ai-usage.md`.

**Validação:** Suíte do backend executada com PostgreSQL do Docker Compose: 396 testes aprovados e 1 erro de ambiente (permissão do Windows ao limpar `backend/.pytest/tmp`). O arquivo afetado (`tests/test_database.py`) foi reexecutado com outro diretório temporário: 14 testes aprovados, totalizando 397. Os nomes e o comportamento dos testes citados na seção da R1 foram conferidos no código. Nenhum código foi alterado.

**Observações:** As pendências identificadas nesta revisão foram tratadas na etapa seguinte, registrada abaixo.

### 11/12/2026 — `docker compose up` em máquina limpa e seções obrigatórias do README

**Ferramenta:** Claude Code.

**Categoria:** Implementação / Testes / Documentação.

**Objetivo:** Atender aos itens do desafio que a revisão de conformidade apontou como pendentes: subir a aplicação com `docker compose up` sem preparação prévia e incluir no README as seções de decisões de arquitetura, trade-offs e o que ficou de fora.

**Contribuição:** Valores padrão de desenvolvimento para as variáveis do banco no `docker-compose.yml`. Suporte a `JWT_SECRET_KEY_FILE` em `Settings`, com geração da chave no `CMD` do Dockerfile e armazenamento no volume `backend_data` (ADR-027). Uma primeira versão gerava a chave só na memória do processo da API; ao validá-la, constatou-se que `docker compose exec ... alembic current` falhava por falta da chave. Essa versão foi substituída pela abordagem com arquivo. No README, foram adicionadas as seções "Início rápido", "Decisões de arquitetura", "Decisões sobre pontos ambíguos do enunciado", "Trade-offs aceitos conscientemente" e "O que ficou de fora e o que eu faria com mais tempo", e atualizada a seção do Docker Compose. Três testes novos em `tests/test_config.py` (cinco casos) cobrem leitura do arquivo, prioridade da variável direta, arquivo ausente e chave curta.

**Arquivos afetados:** `docker-compose.yml`, `backend/Dockerfile`, `backend/app/core/config.py`, `backend/tests/test_config.py`, `README.md`, `docs/decisions.md`, `docs/ai-usage.md`.

**Validação:** Cópia limpa dos arquivos versionados, sem `.env`, executada como projeto Compose separado em portas alternativas: imagem construída, migrations até `0003`, aviso de geração da chave, `alembic current` via `exec` em `0003 (head)`, cadastro, login e `/auth/me` funcionando, token válido após reiniciar o backend e `create-admin` carregando a configuração até a solicitação de senha. Containers e volumes da cópia foram removidos ao final. `tests/test_config.py`: 21 testes aprovados; suíte completa do backend com PostgreSQL: 402 testes aprovados. Frontend: `npm run test:unit` (7/7) e `npm run build` aprovados; `npm run lint` com 7 erros e 1 aviso, registrados no README e não corrigidos nesta etapa.

**Observações:** O ambiente da desenvolvedora, que já tem `JWT_SECRET_KEY` no `.env`, continua usando essa chave. A mudança só vale para o container dela depois de `docker compose up -d --build backend`.

### 11/12/2026 — Tour de primeiro acesso

**Ferramenta:** Claude Code.

**Categoria:** Planejamento / Implementação / Testes / Documentação.

**Objetivo:** Apresentar as funções principais ao usuário no primeiro acesso, com opção de repetir pelo menu do perfil.

**Contribuição:** Comparação de bibliotecas e estratégias de persistência, plano aprovado pela desenvolvedora (que autorizou o uso do driver.js) e implementação conforme a ADR-028. O texto pedido para o painel de controle citava credenciais, que o painel não gerencia, e foi corrigido.

**Arquivos afetados:** `frontend/lib/onboarding.ts`, `frontend/components/onboarding.tsx`, `frontend/app/agenda/onboarding.css`, `frontend/scripts/onboarding-test.mjs`, `frontend/components/workspace.tsx`, `frontend/components/ui/icon.tsx`, `frontend/app/agenda/page.tsx`, `frontend/package.json`, `frontend/package-lock.json`, READMEs e `docs/decisions.md`.

**Validação:** `npm run test:unit` (11 testes), checagem de tipos e `npm run build` passaram. O fluxo foi automatizado no Edge, com uma API falsa, nos perfis `user` e `admin`, sem salas, com movimento reduzido e nas larguras de 390, 820 e 1366 px. O `npm run lint` mantém os erros anteriores e nenhum novo. Não houve teste com o backend real nem com leitor de tela.

### 11/12/2026 — Revisão final da documentação e diagramas

**Ferramenta:** Claude Code.

**Categoria:** Revisão / Testes / Documentação.

**Objetivo:** Transformar o README em uma apresentação objetiva para a entrega, sem perder nenhum item obrigatório do desafio, registrar o deploy público e criar diagramas técnicos.

**Contribuição:** Análise do código, das migrations, dos testes, do Compose e da documentação existente antes da reescrita. O README foi reorganizado: o número de linhas ficou igual (330 → 331), mas o texto caiu de 4.963 para 3.231 palavras (−35%), com parágrafos curtos e tabelas no lugar de blocos longos. A reorganização cobre links de produção, limitações dos planos gratuitos, funcionalidades, stack com versões conferidas, execução local, decisões, R1, mapeamento de R1–R7 para os testes, decisões sobre ambiguidades, trade-offs, bônus e uso de IA. Os detalhes por endpoint saíram do README, pois já estão no Swagger e nas ADRs. Criados `docs/diagrams/architecture.md` e `docs/diagrams/reservation-sequence.md`. O DER já existente em `docs/database.md` foi mantido, com a legenda atualizada e as restrições que o Mermaid não representa. Adicionada a ADR-029 (planos gratuitos) e atualizadas as referências ao deploy em `docs/architecture.md`, `docs/decisions.md` e `docs/tasks.md`. A orientação recebida citava o Codex para esta revisão, mas ela foi feita pelo Claude Code.

**Arquivos afetados:** `README.md`, `docs/diagrams/architecture.md` (novo), `docs/diagrams/reservation-sequence.md` (novo), `docs/database.md`, `docs/decisions.md`, `docs/architecture.md`, `docs/tasks.md`, `docs/ai-usage.md`.

**Validação:** Suíte do backend em container avulso contra o PostgreSQL local do Compose, com schemas temporários: 402 testes aprovados. O comando de teste documentado no README foi executado nos arquivos de concorrência e banco (18 aprovados). Frontend: `npm run test:unit` com 11 aprovados; `npm run lint` com 7 erros e 1 aviso preexistentes. Os três endereços de produção responderam 200; a primeira chamada à API levou cerca de 44 s. Nenhum código, configuração ou teste foi alterado.

**Observações:** O uso de IA na configuração da hospedagem não estava registrado e depende de confirmação da desenvolvedora. A renderização dos diagramas Mermaid no GitHub não foi verificada.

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
