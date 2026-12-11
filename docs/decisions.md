# Decisões Técnicas — Sala Livre

Registro resumido das decisões do projeto. Cada ADR traz a decisão, o motivo, as alternativas descartadas e o custo aceito. A versão anterior, mais detalhada, está no histórico do Git.

## Fundamentos

### ADR-001 — Monorepo

- **Decisão:** backend, frontend e documentação no mesmo repositório, em pastas independentes.
- **Motivo:** uma única entrega, com versionamento e documentação centralizados.
- **Alternativa:** repositórios separados.
- **Trade-off:** cada aplicação mantém suas próprias dependências e configurações no mesmo repositório.

### ADR-002 — FastAPI

- **Decisão:** backend em Python com FastAPI e Pydantic.
- **Motivo:** validação declarativa, Swagger gerado a partir do código e boa integração com SQLAlchemy.
- **Alternativas:** Django, Flask e Node.js.
- **Trade-off:** persistência, migrations e autenticação precisam ser configuradas explicitamente.

### ADR-003 — PostgreSQL

- **Decisão:** PostgreSQL como banco principal.
- **Motivo:** transações, bloqueios de linha e exclusion constraints com intervalos de tempo, recurso usado na R1.
- **Alternativas:** MySQL e SQLite, que não oferecem a exclusion constraint.
- **Trade-off:** exige um serviço de banco, resolvido com Docker Compose.

### ADR-004 — Arquitetura em camadas

- **Decisão:** `routers` (HTTP) → `services` (regras e transações) → `models` (SQLAlchemy), com `schemas` para entrada e saída.
- **Motivo:** separar regras de negócio do protocolo HTTP e facilitar os testes.
- **Alternativas:** código sem camadas, ou arquiteturas mais elaboradas, com repositórios e unidades de trabalho.
- **Trade-off:** mais arquivos, sem abstrações extras.

### ADR-005 — Status da sala separado da disponibilidade

- **Decisão:** `is_active` representa só o estado administrativo. A disponibilidade é calculada a partir das reservas ativas.
- **Motivo:** evitar informação duplicada e inconsistente.
- **Trade-off:** a disponibilidade é calculada a cada consulta.

### ADR-006 — Backend primeiro

- **Decisão:** concluir e testar o backend antes do frontend.
- **Motivo:** os requisitos obrigatórios e os critérios de maior peso estão na API.
- **Trade-off:** o frontend dependia do tempo restante. Foi entregue como bônus.

### ADR-007 — Modelagem e correção incremental do schema

- **Decisão:** três tabelas (`users`, `rooms`, `reservations`). Papéis e status como texto com CHECK, duração validada por CHECK e cancelamento registrado com responsável e instante. Divergências da `0001` corrigidas em uma nova migration, a `0002`.
- **Motivo:** impedir estados inválidos mesmo em gravações fora do ORM e manter a evolução do schema rastreável.
- **Alternativas:** reescrever a `0001`, que não atualizaria bancos já migrados, ou usar ENUMs nativos.
- **Trade-off:** a `0002` precisa aceitar os dois estados anteriores da `0001`. Dados inválidos impedem a migração.

### ADR-008 — Fuso de Teresina

- **Decisão:** regras de dia e horário no fuso `America/Fortaleza`, a zona IANA que cobre o Piauí (`America/Teresina` não existe). Datas armazenadas como `TIMESTAMPTZ`.
- **Motivo:** aplicar R4 e "mesmo dia" na localidade definida, independentemente do servidor.
- **Alternativas:** fuso do sistema operacional ou offset fixo.
- **Trade-off:** salas em outros fusos exigiriam fuso por sala.

### ADR-009 — Branches `main` e `dev`

- **Decisão:** `main` guarda as versões estáveis e `dev` recebe o desenvolvimento. Cada módulo é integrado à `main` após os testes.
- **Motivo:** fluxo simples para um desenvolvimento individual com prazo curto.
- **Alternativas:** trabalhar direto na `main`, Git Flow ou branches por funcionalidade.
- **Trade-off:** as branches precisam ser sincronizadas, e trabalhos incompletos na `dev` podem atrasar uma integração.

## Autenticação e usuários

### ADR-010 — JWT

- **Decisão:** JWT HS256 com expiração configurável (30 minutos por padrão), contendo apenas o ID do usuário. A chave tem no mínimo 32 caracteres, não tem valor padrão no código e é protegida por `SecretStr`. O papel é lido do banco a cada requisição (`get_current_user`, `require_admin`).
- **Motivo:** uma única API emite e valida os tokens, e mudanças de papel valem imediatamente.
- **Alternativas:** RS256, que só se justifica com vários serviços, ou chave fixa no código.
- **Trade-off:** não há refresh nem revogação: o token vale até expirar. Cada requisição faz uma leitura extra no banco.

### ADR-011 — Administradores criados por linha de comando

- **Decisão:** `python -m app.cli create-admin`, com a senha digitada de forma oculta e hash Argon2id. O cadastro público sempre cria o papel `user`.
- **Motivo:** nenhuma rota pública de elevação de privilégio e nenhuma senha padrão no repositório.
- **Alternativas:** endpoint com parâmetro de papel, seed com senha fixa ou SQL manual.
- **Trade-off:** criar o primeiro administrador exige acesso ao ambiente.

### ADR-025 — Gestão de papéis pela API

- **Decisão:** administradores listam usuários (`GET /users`) e alteram papéis (`PATCH /users/{id}/role`). O CLI da ADR-011 continua sendo o único caminho para criar o primeiro administrador.
- **Salvaguardas:** um administrador não altera o próprio papel, e o último administrador não pode ser rebaixado. A segunda regra é protegida por bloqueio de linhas e tem teste de concorrência.
- **Alternativa:** manter os papéis só pelo CLI.
- **Trade-off:** não há histórico de mudanças de papel, e `GET /users` não é paginado.

## Salas

### ADR-012 — Transação nos serviços de escrita

- **Decisão:** os serviços confirmam (`commit`) ou desfazem (`rollback`) a transação já aberta pela autenticação, em vez de abrir outra.
- **Motivo:** abrir uma nova transação falharia, porque a autenticação já iniciou uma, e o controle transacional fica na camada de serviços.
- **Alternativas:** `db.begin()`, savepoints ou commit no router.
- **Trade-off:** a sessão não deve acumular escritas não relacionadas antes de chamar o serviço.

### ADR-013 — Listagem de salas

- **Decisão:** `GET /rooms` para qualquer usuário autenticado, com salas ativas e inativas, ordenadas por ID e sem paginação.
- **Motivo:** o enunciado exige paginação só nas reservas, e ocultar salas inativas seria uma regra não pedida.
- **Trade-off:** pode exigir paginação se o volume crescer.

### ADR-014 — Edição completa de salas

- **Decisão:** `PUT /rooms/{id}` substitui nome, número, capacidade e localização e preserva o status.
- **Motivo:** reaproveita as validações do cadastro.
- **Alternativa:** `PATCH` parcial, que exigiria outro contrato.
- **Trade-off:** todos os campos obrigatórios precisam ser enviados.

### ADR-015 — Desativação de salas

- **Decisão:** `PATCH /rooms/{id}/deactivate`, sem corpo e idempotente. As reservas existentes são preservadas.
- **Motivo:** a intenção fica explícita no endpoint, e a reativação não é liberada sem querer.
- **Alternativas:** excluir a sala, que perderia o histórico, ou responder 409 a repetições.
- **Trade-off:** não há reativação.

## Reservas

### ADR-016 — Criação de reservas e concorrência

- **Decisão:**
  - **R1:** exclusion constraint `ex_reservations_no_overlap` (migration `0003`, com `btree_gist`) sobre `room_id` e `tstzrange(start_at, end_at, '[)')`, só para reservas ativas. A violação vira 409.
  - **R5 e R7:** transação READ COMMITTED com bloqueios `SELECT ... FOR UPDATE` na ordem usuário → sala. A desativação também bloqueia a sala.
  - **R2 e R5:** o relógio (`clock_timestamp()`) é lido depois da espera pelos bloqueios.
  - **R3 e R4:** validadas no schema.
  - Deadlock ou timeout de bloqueio resultam em rollback e 503, sem nova tentativa automática.
- **Motivo:** consultar a disponibilidade antes do INSERT não impede a corrida entre requisições simultâneas. A constraint garante a R1 no banco, inclusive para gravações fora da API.
- **Alternativas:** apenas bloqueios na aplicação, em que a R1 dependeria de todo código respeitá-los, ou isolamento SERIALIZABLE, que exigiria repetir as transações abortadas.
- **Trade-off:** R5 e R7 dependem de quem grava seguir o protocolo do serviço. Criações do mesmo usuário e da mesma sala ficam serializadas, o que é aceitável para o volume esperado.
- **Referências:** [exclusion constraints](https://www.postgresql.org/docs/16/rangetypes.html#RANGETYPES-CONSTRAINT), [READ COMMITTED](https://www.postgresql.org/docs/16/transaction-iso.html#XACT-READ-COMMITTED).

### ADR-017 — Listagem de reservas

- **Decisão:** `GET /reservations` paginado (página padrão de 20 itens, máximo de 100), ordenado por início e ID. Usuários veem só as próprias reservas. Administradores veem todas e podem filtrar por sala, usuário e período. Os filtros de data retornam reservas com algum trecho no período.
- **Motivo:** atende aos requisitos de visibilidade e filtros. A paginação por número de página é simples.
- **Alternativa:** paginação por cursor.
- **Trade-off:** contagem e itens são duas consultas e, com escritas simultâneas, podem refletir instantes ligeiramente diferentes.

### ADR-018 — Cancelamento e R6

- **Decisão:** `PATCH /reservations/{id}/cancel` pelo dono ou por um administrador, ambos com pelo menos uma hora de antecedência (exatamente uma hora é aceita). O registro é preservado com `cancelled_at` e `cancelled_by`. Bloqueios na ordem solicitante → sala → reserva, com o relógio lido depois deles. Repetir o cancelamento retorna os dados originais.
- **Motivo:** cumpre R6 e preserva o histórico. A ordem dos bloqueios é a mesma da criação, o que reduz o risco de deadlock.
- **Alternativas:** liberar administradores do prazo, que contraria a R6, ou responder 409 a repetições.
- **Trade-off:** o bloqueio da sala aumenta a contenção, em troca de um protocolo único.

### ADR-019 — Disponibilidade por sala e data

- **Decisão:** `GET /rooms/{id}/availability?date=` retorna os intervalos livres entre 07:00 e 20:00, em uma única consulta. Sala inativa retorna `is_active: false` e lista vazia. A resposta não expõe quem reservou.
- **Motivo:** status e ocupação lidos juntos, com privacidade preservada.
- **Alternativa:** responder 409 para sala inativa.
- **Trade-off:** a consulta é informativa e não reserva nada. A criação valida tudo de novo.

## Qualidade e infraestrutura

### ADR-020 — Erros e limites operacionais

- **Decisão:** erros de negócio no formato `{"detail": "mensagem"}`. Erros de validação (422) contêm só `loc`, `msg` e `type`, em português e sem ecoar o valor enviado. Falhas do banco viram 503 ou 500 genéricos. Timeout de conexão de 5 s e de bloqueio de 5.000 ms, configuráveis.
- **Motivo:** não expor senhas, tokens ou detalhes internos, e não deixar requisições esperando indefinidamente.
- **Alternativa:** um novo formato de erro, que quebraria os contratos existentes.
- **Trade-off:** mensagens genéricas reduzem o diagnóstico para o cliente.

### ADR-021 — Backend no Docker Compose, sem preparação prévia

- **Decisão:** imagem `python:3.12-slim` com usuário sem root. O backend espera o banco ficar saudável, aplica as migrations e inicia a API. O Compose tem valores padrão de desenvolvimento, então o `.env` é opcional. Sem `JWT_SECRET_KEY`, o container gera uma chave aleatória na primeira subida e a guarda no volume `backend_data`.
- **Motivo:** o desafio exige que `docker compose up` suba a aplicação e o banco em uma máquina limpa, sem segredo no repositório.
- **Alternativas:** `.env` obrigatório, chave fixa no Compose ou chave só na memória. Esta última foi testada e descartada, porque os comandos executados com `docker compose exec` não a recebiam.
- **Trade-off:** apagar o volume invalida os tokens emitidos. Com várias réplicas, as migrations precisariam de uma etapa separada.

### ADR-029 — Publicação em planos gratuitos

- **Decisão:** frontend na Vercel, backend no Render e PostgreSQL no Neon, todos em planos gratuitos.
- **Motivo:** publicar o projeto sem custo de hospedagem.
- **Trade-off:** o Render suspende o serviço após cerca de 15 minutos sem uso. A primeira requisição seguinte espera a reinicialização (cerca de 44 s, medido em 11/12/2026), e o proxy do frontend pode responder 503 nesse intervalo. Não há garantia de disponibilidade. As configurações das plataformas ficam fora do repositório.

## Frontend

### ADR-022 — Autenticação por rotas Next.js e cookie HttpOnly

- **Decisão:** o navegador fala só com o Next.js. Os Route Handlers guardam o JWT em cookie HttpOnly e chamam a API pelo servidor. Gravações exigem `Origin` igual ao do próprio site.
- **Motivo:** o token não fica acessível ao JavaScript, e o backend dispensa CORS.
- **Alternativa:** chamar a API direto do navegador, com o token em localStorage.
- **Trade-off:** uma chamada a mais por requisição. Sair da conta apaga o cookie, mas não revoga o JWT.

### ADR-023 — Calendário com consultas diárias

- **Decisão:** o calendário consulta a disponibilidade de cada dia visível, com até quatro requisições simultâneas.
- **Motivo:** reaproveitar o endpoint exigido pelo desafio, sem criar um endpoint só para a interface.
- **Alternativa:** endpoint de disponibilidade por período.
- **Trade-off:** até 42 requisições por mês exibido, sem uma visão consistente do mês inteiro.

### ADR-024 — Reservas no frontend com validação final na API

- **Decisão:** a interface antecipa duração e horário e evita envios duplicados, mas a API decide todas as regras. Os horários são enviados com o offset de Teresina.
- **Motivo:** dar retorno rápido ao usuário sem duplicar a autoridade das regras.
- **Trade-off:** em falha de rede, o resultado fica incerto e o usuário deve atualizar a lista antes de tentar de novo.

### ADR-026 — Conflitos no modal de nova reserva

- **Decisão:** o modal usa o endpoint de disponibilidade para mostrar a linha do tempo do dia e avisar sobre conflitos antes do envio. Após um 409, a disponibilidade é consultada de novo.
- **Motivo:** informar o conflito antes do envio, sem mudar a API.
- **Alternativas:** comparar o texto da mensagem de erro ou adicionar códigos de erro à API.
- **Trade-off:** os limites das regras existem no backend e no frontend e precisam mudar juntos.

### ADR-027 — Redesign das telas

- **Decisão:** base neutra, com o verde só na barra lateral, na ação principal e no foco. Cores com significado (verde livre, âmbar ocupado, vermelho cancelado), sempre acompanhadas de texto. Tokens de estilo centralizados.
- **Motivo:** destacar a informação usada no dia a dia, sem mudar regras nem a API.
- **Alternativas:** biblioteca de componentes ou novos endpoints por motivo visual.
- **Trade-off:** a tela de salas faz uma consulta de disponibilidade por sala ativa.

### ADR-028 — Tour de primeiro acesso

- **Decisão:** driver.js 1.14.0, com etapas filtradas pelo papel. A conclusão fica registrada em `localStorage`, por usuário.
- **Motivo:** biblioteca MIT sem dependências. O estado do tour é preferência de interface e não justifica migration.
- **Alternativas:** react-joyride (dez dependências), shepherd.js (licença AGPL), componente próprio ou persistência no banco.
- **Trade-off:** o convite reaparece em outro navegador ou após limpar os dados do navegador.
