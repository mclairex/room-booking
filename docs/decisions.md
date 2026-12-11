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

**Status:** Implementada e validada.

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

**Status:** Implementada e validada.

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

**Status:** Implementada e validada para o backend.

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

## ADR-007 — Modelagem principal e correção incremental do schema

**Status:** Aceita para os atributos aprovados; concorrência permanece proposta.

### Contexto

A implementação inicial apresentava divergências em relação à modelagem aprovada, e a migration `0001` já havia sido commitada e aplicada. O dicionário completo está em [database.md](database.md).

### Decisão

Manter três tabelas: `users`, `rooms` e `reservations`. Utilizar INTEGER com identidade, papéis e status fixos como VARCHAR(20) com CHECK, `password_hash` como TEXT, número de sala opcional sem UNIQUE e histórico de cancelamento com responsável e instante consistentes. Garantir duração de 30 minutos a 4 horas com CHECK. Criar `0002` para corrigir a estrutura, preservando a versão commitada de `0001`.

### Justificativa

Alinhar documentação, modelos e banco, manter a evolução rastreável e impedir estados inválidos mesmo quando a escrita não passa pelo ORM. A migração aceita a versão original e a variante local anteriormente editada de `0001`.

### Alternativas consideradas

- Editar novamente `0001`: não atualiza bancos que já executaram essa revisão.
- Manter ENUMs nativos: válidos tecnicamente, mas divergentes da modelagem aprovada e com ciclo próprio de tipos no PostgreSQL.
- Tabelas adicionais de papéis: desnecessárias para dois papéis fixos.
- Corrigir ou truncar registros incompatíveis automaticamente: poderia modificar dados sem uma decisão explícita.

### Trade-offs

A migração corretiva precisa acomodar dois estados anteriores. Dados inválidos impedem sua aplicação. Seu downgrade remove os campos que não existiam na versão original e pode ser impedido por dados maiores que os limites antigos; não deve ser usado sem avaliar perda de dados.

## ADR-008 — Fuso de negócio de Teresina e configuração por ambiente

**Status:** Aceita.

### Contexto

A desenvolvedora definiu Teresina/Piauí como localidade de negócio. O nome anteriormente sugerido `America/Teresina` não existe na base IANA.

### Decisão

Utilizar `America/Fortaleza`, zona IANA que abrange o Piauí, conforme a [tzdb](https://github.com/eggert/tz/blob/main/zone1970.tab). Configurar essa zona na aplicação, nas sessões PostgreSQL da aplicação e do Alembic e no Compose. Utilizar TIMESTAMPTZ e objetos Python com fuso. Ler o `.env` por caminho absoluto a partir da raiz do repositório; exigir DATABASE_URL sem credenciais padrão no código.

### Justificativa

Aplicar as regras de dia e horário na localidade solicitada, preservar instantes e tornar a configuração independente do diretório de execução. Atualizar salas pelo ORM com `onupdate=func.now()` evita datas Python sem fuso.

### Alternativas consideradas

- `America/Teresina`: identificador inexistente, rejeitado por Python e PostgreSQL.
- Fuso do sistema operacional ou diretório atual: gera diferenças entre máquinas e comandos.
- Offset fixo: não expressa a localidade nem suas regras históricas.
- Trigger de atualização: dispensável nesta etapa, em que a aplicação gerencia `updated_at`.

### Trade-offs

TIMESTAMPTZ não armazena o nome da zona original. A atualização de `updated_at` pelo ORM não cobre SQL executado diretamente. As futuras validações HTTP de R2, R4 e R6 deverão usar a zona configurada; configurar o fuso não implementa essas regras. Um `.env` válido é necessário para carregar configurações do banco. Alterar credenciais no Compose não modifica usuários de volumes PostgreSQL já existentes.

## ADR-009 — Fluxo simplificado de branches main e dev

**Status:** Aceita.

### Contexto

O Sala Livre é desenvolvido individualmente e possui prazo reduzido. A desenvolvedora definiu um fluxo que preserve versões estáveis e permita desenvolver novas funcionalidades com organização proporcional ao projeto.

### Decisão

Utilizar duas branches de longa duração:

- `main`: mantém as versões estáveis do projeto.
- `dev`: concentra o desenvolvimento de novas funcionalidades e os ajustes em andamento.

Após a implementação e validação de cada módulo, integrar as alterações de `dev` à `main`. Antes da integração, executar os testes relevantes e revisar as alterações e a documentação correspondente.

### Justificativa

- Manter uma referência estável enquanto o desenvolvimento continua.
- Organizar a integração por módulos implementados e validados.
- Adotar um fluxo simples para o desenvolvimento individual e o prazo disponível.

### Alternativas consideradas

- Desenvolver diretamente em `main`: reduz etapas, mas mistura alterações em andamento com a referência estável.
- Utilizar Git Flow completo ou branches por funcionalidade: oferece maior isolamento, mas acrescenta gerenciamento que não foi considerado necessário para o contexto atual.

### Trade-offs

O fluxo exige manter as branches sincronizadas e validar as alterações antes de cada integração. Como as funcionalidades compartilham `dev`, trabalhos incompletos podem dificultar a integração de um módulo isolado. As branches organizam o trabalho, mas não substituem testes, revisão ou cópias remotas do repositório.

## ADR-010 — Configuração inicial do JWT

**Status:** Configuração, geração, validação, login HTTP, identificação do usuário e dependência de autorização administrativa implementados. Provisionamento definido na ADR-011.

### Contexto

A verificação de credenciais já existe, mas a autenticação por token precisa de uma chave de assinatura e de um prazo de expiração explícitos.

### Decisão

Configurar `JWT_SECRET_KEY` como segredo obrigatório de pelo menos 32 caracteres, sem valor padrão no código. Gerar uma chave aleatória localmente e mantê-la no `.env` ignorado pelo Git. Restringir `JWT_ALGORITHM` a `HS256` e usar `ACCESS_TOKEN_EXPIRE_MINUTES` positivo, com valor inicial configurável de 30 minutos. Representar a chave com `SecretStr` para ocultá-la na representação textual e na serialização JSON das configurações.

### Justificativa

Uma única API pode assinar e verificar tokens com uma chave compartilhada, sem infraestrutura adicional de chaves assimétricas. Exigir configuração explícita evita uma chave padrão distribuída no repositório. A validação do algoritmo na configuração será complementada por uma lista explícita de algoritmos na futura decodificação.

### Alternativas consideradas

- RS256: útil quando diferentes serviços verificam tokens sem poder emiti-los, mas acrescenta gerenciamento de pares de chaves desnecessário no escopo atual.
- Chave fixa no código: expõe o segredo e permite reutilização indevida entre ambientes.
- Expiração sem configuração: dificulta ajustes e testes.

### Trade-offs

Quem conhece a chave HS256 pode emitir tokens; sua troca invalida os tokens assinados com a chave anterior quando o verificador deixa de aceitá-la. Trinta minutos é um valor inicial técnico, ajustável por ambiente, não um requisito da GreenWave. O limite de caracteres não comprova aleatoriedade; a geração deve usar uma fonte criptograficamente segura. `SecretStr` reduz exposição acidental, mas não substitui o cuidado com logs e acesso explícito ao segredo. `create_access_token` gera tokens com o ID do usuário como `sub` textual e instantes `iat` e `exp` em UTC, sem credenciais ou papéis no payload.

`decode_access_token` verifica assinatura com uma lista explícita contendo apenas HS256, exige `sub`, `iat` e `exp` e converte o identificador em inteiro. Falhas de formato, assinatura ou validade temporal geram `InvalidAccessTokenError`, sem expor detalhes internos. A validação do token não confirma a existência do usuário no banco.

`POST /auth/login` recebe credenciais em JSON, acompanhando o formato do cadastro, e retorna `access_token` e `token_type` como `bearer`. Não é uma implementação do fluxo OAuth2 Password, que usa formulário. E-mail inexistente e senha incorreta retornam a mesma resposta 401 com `WWW-Authenticate: Bearer`; dados inválidos retornam 422. Respostas de sucesso usam `Cache-Control: no-store` e `Pragma: no-cache`.

`get_current_user`, em `app/core/dependencies.py`, usa HTTP Bearer e consulta o usuário pelo ID extraído do JWT. Tokens inválidos e usuários inexistentes produzem uma resposta genérica 401 com `WWW-Authenticate: Bearer`. A consulta por requisição permite rejeitar tokens de usuários removidos e disponibiliza o papel atual do banco para a futura autorização. `GET /auth/me` demonstra essa proteção e usa o schema de resposta pública. Não há refresh tokens nem revogação individual de tokens implementados.

`require_admin` reutiliza `get_current_user` e exige o papel `admin` do registro atual do banco, retornando 403 para usuários autenticados sem essa permissão. O papel não é obtido do token; uma alteração no banco afeta as requisições seguintes mesmo com o mesmo JWT. Uma dependência específica é suficiente para os dois papéis fixos; não foi introduzido um sistema genérico de permissões. A integração dessa autorização às operações administrativas de salas ocorrerá na implementação dessas rotas.

## ADR-011 — Provisionamento de administradores por comando local

**Status:** Implementada.

### Contexto

O cadastro público deve criar somente usuários comuns, mas as operações administrativas exigem uma forma de provisionar contas `admin`.

### Decisão

Disponibilizar `python -m app.cli create-admin --name ... --email ...` a operadores com acesso ao ambiente da aplicação e ao banco configurado. Solicitar senha e confirmação com `getpass`, cancelando se a entrada oculta não for suportada. Usar `UserCreate` para validação e uma operação específica `create_admin_user` que reutiliza a mesma persistência transacional e hash Argon2id do cadastro. O papel do cadastro público permanece fixo em `user`. E-mails existentes são rejeitados sem promoção ou troca de senha.

### Justificativa

O comando não expõe uma rota pública de criação de administradores, dispensa uma senha padrão no repositório e evita incluir a senha no histórico de comandos. Um helper privado compartilha a gravação entre cadastro público e provisionamento, sem aceitar papéis arbitrários nos schemas HTTP.

### Alternativas consideradas

- Endpoint público com parâmetro de papel: permitiria elevação indevida de privilégios.
- Seed com senha fixa: distribuiria credenciais conhecidas.
- SQL manual: exigiria gerar o hash separadamente e repetiria validações fora da aplicação.
- Promover automaticamente um e-mail existente: alteraria privilégios de uma conta sem uma operação explícita de promoção.

### Trade-offs

É necessário acesso confiável ao ambiente para executar o comando. O comando cria contas novas; não implementa promoção, rebaixamento ou troca de senhas. Nome e e-mail podem aparecer no histórico de comandos, mas a senha não é aceita como argumento. O código de saída é 0 no sucesso e 1 nas falhas tratadas; erros de uso dos argumentos seguem o comportamento do argparse. Não foi criado um administrador no banco de uso da aplicação nesta implementação.

## ADR-012 — Transação do serviço de cadastro de salas

**Status:** Implementada para o cadastro de salas; não define a estratégia de concorrência de reservas.

### Contexto

O SQLAlchemy inicia uma transação automaticamente na consulta do usuário feita pela autenticação. O futuro endpoint administrativo compartilhará essa sessão com o serviço. Executar outro `Session.begin()` nessa situação causa erro de transação já iniciada.

### Decisão

O serviço `create_room` adiciona a sala, confirma a transação com `commit` e executa `rollback` quando a persistência lança `SQLAlchemyError`, propagando o erro. Após o commit, `refresh` carrega os atributos do banco. O estado ativo utiliza os defaults existentes, sem receber `is_active` na entrada.

### Justificativa

Funciona tanto em uma sessão nova quanto após a leitura de autenticação, mantendo a conclusão da escrita na camada de serviços. Reutiliza a sessão já existente sem alterar a autenticação, introduzir sessões extras ou criar uma abstração de unidade de trabalho.

### Alternativas consideradas

- `with db.begin()`: conflita com a transação já aberta pela autenticação.
- `begin_nested()`: cria um savepoint, mas não confirma a transação externa.
- Confirmar a transação no router: desloca para a camada HTTP uma responsabilidade atribuída aos serviços.

### Trade-offs

O commit confirma toda a transação da sessão; o chamador não deve acumular escritas não relacionadas antes de chamar este serviço. A função não deve ser composta como etapa intermediária de uma transação maior. `refresh` após o commit inicia uma nova leitura; eventual falha dessa leitura não desfaz a gravação já confirmada. Operações futuras de reservas exigirão limites transacionais e protocolos de bloqueio próprios, ainda pendentes.

## ADR-013 — Contrato inicial da listagem de salas

**Status:** Implementada.

### Contexto e decisão

RF07 permite a listagem de salas por usuários e administradores. `GET /rooms` exige `get_current_user` e retorna 200 com uma lista de `RoomResponse`, ordenada por ID crescente, ou `[]` quando vazia. Inclui salas ativas e inativas com seu status explícito; os requisitos não estabelecem ocultação de salas inativas. Credenciais ausentes ou inválidas retornam 401.

### Justificativa, alternativas e trade-offs

Reutilizar o schema público e a autenticação existentes mantém o contrato simples. Filtrar implicitamente por salas ativas introduziria uma restrição de visualização não documentada. Não foram adicionados filtros ou paginação: a paginação obrigatória do RF15 refere-se às reservas. A ordenação por ID torna a resposta determinística. Retornar todas as salas é suficiente para o escopo atual, mas poderá exigir paginação se o volume crescer. A consulta fica no serviço, sem commit por ser somente leitura, e não representa uma consulta de disponibilidade.

## ADR-014 — Edição completa dos dados descritivos de salas

**Status:** Implementada.

### Contexto e decisão

RF06 exige edição de salas por administradores. `PUT /rooms/{room_id}` reutiliza `RoomCreate` para substituir nome, número, capacidade e localização, retornando `RoomResponse` com 200. Nome, capacidade e localização são obrigatórios; número omitido ou nulo remove o valor anterior. `is_active`, ID e timestamps não são aceitos no corpo. Salas ativas e inativas podem ter seus dados editados, preservando o status. O ID no caminho é validado como INTEGER positivo. Sala inexistente gera uma exceção de serviço convertida em 404 pelo router. A escrita segue commit, rollback e refresh, com os mesmos limites descritos na ADR-012.

### Justificativa, alternativas e trade-offs

Uma atualização completa permite reutilizar validações sem duplicar schemas. `PATCH` exigiria definir campos omitidos versus nulos e um contrato adicional de atualização parcial, sem exigência atual. O nome `RoomCreate` no contrato OpenAPI é compartilhado com o cadastro por representar exatamente os mesmos dados editáveis. A desativação permanece uma operação separada, ainda pendente. A atualização altera apenas dados da sala e não modifica reservas. Escritas concorrentes no mesmo campo seguem o comportamento padrão do banco, sem detecção de versão; a estratégia de concorrência para reservas não é definida por este endpoint. Uma requisição com dados idênticos pode não emitir UPDATE nem alterar `updated_at`.

## ADR-015 — Desativação administrativa de salas

**Status:** Implementada para RF08 e RF10. A integração posterior com R7 e concorrência está implementada e documentada na ADR-016.

### Contexto e decisão

RF08 permite desativação por administradores e RF10 exige preservar as reservas existentes. `PATCH /rooms/{room_id}/deactivate` exige `require_admin`, não recebe corpo e retorna `RoomResponse` com 200. O serviço atribui `is_active = False`, confirma a transação e recarrega o registro, seguindo o padrão da ADR-012. Não altera dados descritivos nem reservas. Repetir a operação em uma sala inativa retorna 200 sem nova alteração de estado. Sala inexistente retorna 404; o ID deve ser INTEGER positivo. A sala permanece visível em `GET /rooms`.

### Justificativa e alternativas

Uma operação específica evita liberar reativação implicitamente por meio de um campo booleano genérico de edição. Excluir a sala contrariaria a preservação do histórico. Rejeitar uma repetição com 409 exigiria tratamento adicional do cliente sem modificar o resultado desejado. A atualização parcial é expressa por PATCH e a intenção é explícita no caminho, sem criar um novo schema de entrada para uma operação sem parâmetros adicionais.

### Trade-offs

O endpoint usa um caminho de ação, em vez de um contrato genérico de atualização de status. Não oferece reativação. `updated_at` muda quando há atualização efetiva; uma repetição sequencial não emite UPDATE pelo ORM. O UPDATE adquire o bloqueio de escrita do PostgreSQL até o commit, mas isso não implementa sozinho R7: o futuro serviço de reservas deverá ler e validar o estado sob um protocolo de bloqueio compatível. Nenhuma garantia de concorrência entre desativação e criação de reservas foi concluída nesta etapa. Os testes verificam a preservação integral de reservas ativas e canceladas, sem representar cobertura de R7.

## ADR-016 — Criação de reservas e controle de concorrência

**Status:** Aprovada pela desenvolvedora e implementada para criação de reservas. Listagem e cancelamento posteriores estão documentados nas ADRs 017 e 018; disponibilidade permanece pendente.

### Escopo e contrato

Implementar `POST /reservations` para usuários e administradores autenticados. A entrada contém somente `room_id`, `start_at` e `end_at`; campos extras são rejeitados. O responsável é sempre o usuário autenticado, sem aceitar `user_id` ou permitir criação em nome de terceiros. O papel administrativo não dispensa nenhuma regra de criação.

Datas devem ser strings ISO 8601 com offset explícito ou `Z`; datas sem fuso são rejeitadas. A resposta 201 contém `id`, `room_id`, `user_id`, `start_at`, `end_at`, `status` e `created_at`, com instantes serializados em UTC. O status inicial é `active`. As validações de calendário e funcionamento usam `settings.business_timezone` (`America/Fortaleza`), com início e fim no mesmo dia, a partir de 07:00 e até 20:00, inclusive. A duração deve ficar entre 30 minutos e 4 horas, inclusive.

Respostas implementadas: 401 para autenticação inválida; 404 para sala inexistente; 409 para sobreposição, limite de reservas futuras atingido ou sala inativa; 422 para formato ou período inválido, incluindo início no passado; 503 para falhas temporárias da transação. Mantido o envelope `detail` existente, sem reformular os erros de toda a API nesta etapa.

Listagem, filtros, paginação, cancelamento (R6) e disponibilidade ficam para os próximos incrementos. Esta etapa cobre R1, R2, R3, R4, R5 e R7.

### Concorrência e limites transacionais

1. Usar explicitamente `READ COMMITTED`. Reutilizar a sessão da requisição, inclusive a transação iniciada pela autenticação, sem abrir outro `Session.begin()` dentro dela.
2. Adquirir bloqueios de linha na ordem **usuário → sala**, com `SELECT ... FOR UPDATE`, mantendo-os até o commit ou rollback. Recarregar os atributos ao consultar sob bloqueio para evitar valores antigos no mapa de identidade do SQLAlchemy.
3. Verificar o estado da sala após adquirir seu bloqueio. A desativação deve participar do protocolo com bloqueio e releitura explícitos da sala antes de alterar o estado. Ela não precisa bloquear o usuário.
4. Obter uma referência temporal com `clock_timestamp()` do PostgreSQL depois das esperas pelos bloqueios. Usar essa referência para rejeitar início no passado e contar reservas `active` com `start_at` maior que a referência. Reservas em andamento, passadas ou canceladas não entram no limite de três reservas futuras.
5. Revalidar os dados, contar as reservas futuras após o bloqueio do usuário e inserir na mesma transação. A espera por outra operação não deve permitir confirmar uma solicitação cujo início já passou no momento da validação.
6. Confirmar a escrita no serviço e executar rollback nas falhas de negócio ou de persistência, liberando os bloqueios. Tratar a violação específica de sobreposição como conflito 409; não converter qualquer erro de integridade em conflito de agenda. Falhas de bloqueio/deadlock deverão reverter a transação e retornar erro temporário 503 sem detalhes internos; não repetir automaticamente a criação neste incremento.

Criar uma migration versionada com a extensão `btree_gist`, uma exclusion constraint GiST que combina igualdade de `room_id` e sobreposição de `tstzrange(start_at, end_at, '[)')`, limitada a `status = 'active'`, e um índice parcial `(user_id, start_at)` para a contagem. Intervalos adjacentes, como 09:00–10:00 e 10:00–11:00, são permitidos. A extensão é compartilhada pelo banco e não deverá ser removida no downgrade. Dados existentes incompatíveis devem impedir a migration, sem correção ou exclusão automática. A instalação da extensão exige permissão adequada e deverá ser verificada antes de aplicar a migration.

### Justificativas e alternativas

A exclusion constraint garante R1 no banco, inclusive quando a escrita não passa pelo endpoint. O bloqueio do usuário serializa criações que poderiam ultrapassar R5 em salas diferentes. O bloqueio da sala coordena criação e desativação para R7. Sob READ COMMITTED, a contagem executada depois da aquisição do bloqueio pode enxergar o commit da operação anterior. A consulta de disponibilidade isolada não fornece essas garantias.

Somente bloqueios na aplicação deixariam R1 dependente de todos os escritores respeitarem o protocolo. Usar SERIALIZABLE exigiria tratar abortos e repetição de transações, com maior complexidade neste escopo. Os bloqueios escolhidos serializam também reservas não conflitantes da mesma sala; esse custo é aceito pela simplicidade e pelo volume esperado do projeto. R5 e R7 dependem do protocolo da aplicação e não são garantidas para SQL arbitrário.

`clock_timestamp()` representa o relógio no momento da consulta; `now()` fica fixo no início da transação e pode ficar desatualizado após uma espera por bloqueio. A regra temporal será avaliada no instante de validação após os bloqueios, sem prometer que a resposta de rede chegará antes do início da reserva.

### Validação

A suíte deste incremento passou com 243 testes, incluindo 52 casos novos para reservas. As migrations foram aplicadas e revertidas em schemas isolados; nesta etapa a revisão 0003 ainda não havia sido aplicada ao schema de uso da aplicação. Os cenários abaixo estão cobertos. O timeout de bloqueio foi provocado em um teste real; não foram provocados todos os demais tipos de falha transitória. A revisão final da ADR-020 posteriormente definiu prazos de conexão/bloqueio e a ADR-021 validou a revisão 0003 na execução completa. `refresh` ocorre após o commit e uma eventual falha nessa leitura não desfaz a reserva já confirmada.

- Schemas e HTTP: tipos, limites, campos extras, datas sem fuso, offsets equivalentes, proprietário derivado do token e respostas documentadas.
- Regras: passado, duração e seus limites, mesmo dia, funcionamento, limite de três futuras, reservas canceladas/encerradas e sala inativa.
- Banco: migration e downgrade em schemas isolados, compatibilidade com o metadata, sobreposição impedida por escrita direta, intervalos adjacentes e cancelados permitidos, rollback e reutilização da sessão.
- Concorrência real com conexões independentes e sincronização explícita: mesmo intervalo com dois usuários; duas tentativas do mesmo usuário já com duas reservas, em salas diferentes; criação versus desativação nas duas ordens; releitura após bloqueio e avanço do relógio durante a espera. Verificar estado final persistido e garantir que os testes não dependam apenas de sleeps ou de mocks.
- Executar a suíte completa com PostgreSQL e registrar os resultados efetivamente obtidos.

### Referências

[Intervalos e exclusion constraints no PostgreSQL 16](https://www.postgresql.org/docs/16/rangetypes.html#RANGETYPES-CONSTRAINT), [isolamento READ COMMITTED](https://www.postgresql.org/docs/16/transaction-iso.html#XACT-READ-COMMITTED) e [referências temporais](https://www.postgresql.org/docs/16/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT).

## ADR-017 — Listagem de reservas com paginação e filtros administrativos

**Status:** Implementada para RF12, RF13, RF14 e RF15.

### Contrato e permissões

`GET /reservations` exige autenticação e retorna `ReservationPage` com `items`, `total`, `page` e `page_size`. Usuários comuns consultam somente as próprias reservas, incluindo no total. Administradores consultam todas e podem filtrar por `room_id`, `user_id`, `date_from` e `date_to`. Enviar qualquer filtro como usuário comum retorna 403; apenas paginação é liberada para ambos os papéis. O papel atual é lido pela autenticação existente, sem confiar em papel embutido no token. Campos de consulta desconhecidos são rejeitados com 422.

As páginas começam em 1; o tamanho padrão é 20 e o máximo 100. A ordenação é `start_at ASC, id ASC`. Reservas ativas, canceladas e passadas são incluídas. Páginas além do resultado e filtros sem correspondência retornam 200 com lista vazia e total apropriado, sem consultas extras de existência.

### Semântica temporal

`date_from` e `date_to` são datas de calendário `AAAA-MM-DD`, opcionais e inclusivas no fuso de negócio. O serviço converte o início em meia-noite local e o fim no início do dia seguinte, usando comparações `end_at > início` e `start_at < fim_exclusivo`. Isso retorna qualquer reserva que ocupe algum trecho do período, respeitando os intervalos `[)` já adotados. Os filtros podem ser usados separadamente; quando ambos existem, a data final não pode preceder a inicial. O último dia representável pelo Python não é aceito como limite final, pois o cálculo exige o dia seguinte. Não se aplicam os limites de duração ou horário de funcionamento a uma consulta de calendário.

### Alternativas e trade-offs

Paginação por offset é suficiente para o escopo e permite navegar por número de página. Cursor seria mais adequado a volumes maiores ou navegação sob inserções frequentes, mas acrescentaria um contrato desnecessário agora. O segundo critério por ID torna a ordenação determinística para inícios iguais. O serviço aplica as mesmas condições ao count e aos itens; ambas são consultas separadas sob READ COMMITTED, portanto não representam um snapshot único diante de escritas concorrentes. Nenhuma garantia de snapshot foi acrescentada nem houve mudança de isolamento ou migration.

Filtrar somente pelo início poderia omitir reservas que atravessam o limite inicial; foi adotada interseção com o período, documentada no Swagger e README. Os filtros de negócio ficam exclusivos do papel administrativo conforme RF14. A consulta permanece no serviço e é somente leitura, sem commit ou bloqueios de escrita.

### Mensagens de validação

A validação das datas de criação usa mensagens próprias em português com exemplo para formato inválido e ausência de fuso, evitando mensagens genéricas em inglês ou o prefixo `Value error` nesses casos. Datas dos filtros também recebem orientação em português sobre o formato. O envelope HTTP permanece `detail`, sem padronização global de erros neste incremento. Uma futura interface poderá apresentar ou adaptar a mensagem.

## ADR-018 — Cancelamento de reservas e antecedência mínima

**Status:** Implementada para RF16, RF17, RF18 e R6.

### Contrato e permissões

`PATCH /reservations/{reservation_id}/cancel` exige autenticação e não recebe corpo. Usuários podem cancelar apenas suas reservas; administradores podem cancelar qualquer reserva, também respeitando uma hora de antecedência. O ID deve ser INTEGER positivo. Responde 200 com os campos de `ReservationResponse` mais `cancelled_at` e `cancelled_by`, com instantes em UTC. A reserva não é excluída, e os dados de proprietário, sala, período e criação são preservados.

Sem autenticação retorna 401; reserva inexistente, 404; proprietário diferente sem papel administrativo, 403; prazo insuficiente ou mudança inesperada da sala durante a operação, 409; ID inválido, 422; falhas temporárias de transação, 503 sem detalhes internos. O papel atual é relido sob bloqueio, sem confiar no token. A autorização é verificada mesmo quando a reserva já está cancelada.

Uma repetição autorizada retorna 200 com os dados originais de cancelamento, sem substituir responsável ou instante. A verificação temporal só é necessária na transição de `active` para `cancelled`; retornar um cancelamento já realizado não é um novo cancelamento, mesmo após o início da reserva. Uma sala inativa não impede cancelar uma reserva anterior.

### Transação e concorrência

O serviço reutiliza a sessão e a transação da requisição, sob READ COMMITTED. Adquire bloqueios na ordem **usuário solicitante → sala → reserva**. A sala é identificada por uma leitura inicial e depois bloqueada antes da reserva. A reserva é relida com `populate_existing=True`; se a sala tiver mudado fora desse protocolo entre as leituras, a operação é revertida com conflito. Os dados de autorização e status são verificados sob bloqueio.

Bloquear o solicitante primeiro mantém a ordem usada pela criação e coordena a FK de `cancelled_by`. Bloquear a sala antes da reserva coordena cancelamento, criação e desativação, incluindo a liberação de intervalos na exclusion constraint. O usuário bloqueado é o solicitante, que pode ser um administrador diferente do proprietário. A contagem de futuras só diminui no cancelamento; R5 continua dependendo da contagem sob bloqueio no serviço de criação.

Após os bloqueios, `clock_timestamp()` fornece a referência temporal. A transição é permitida quando `start_at - agora >= uma hora`, incluindo exatamente uma hora. Atualiza `status`, `cancelled_at` e `cancelled_by` na mesma transação; commit confirma todos os campos e rollback desfaz a operação nas falhas. Conflitos temporários usam o tratamento já adotado na criação, sem repetição automática. `refresh` ocorre após o commit e uma falha nessa leitura não desfaz a escrita confirmada.

### Alternativas e trade-offs

Rejeitar toda repetição com 409 faria o cliente tratar como falha uma operação que já atingiu o estado desejado; retornar o registro original simplifica novas tentativas e preserva a auditoria. Permitir que administradores ignorem o prazo contrariaria R6 e RF17. Excluir registros contrariaria RF18. Bloquear também a sala aumenta a contenção, mas mantém um protocolo simples e consistente com os serviços existentes. Não há nova migration: as colunas e a constraint de consistência do cancelamento já existem.

### Validação

Testes HTTP cobrem proprietário/administrador, responsável e instante persistidos, reserva alheia, sala inativa, repetição autorizada inclusive após início, credenciais, IDs, listagem do histórico, liberação de cota e horário e OpenAPI. Testes da regra temporal verificam exatamente uma hora, um microssegundo acima/abaixo e offsets diferentes. Testes PostgreSQL com conexões independentes cobrem dois canceladores, cancelamento/criação nas duas ordens, relógio avançando durante espera, timeout, releitura de cache e rollback sem auditoria parcial por violação real de constraint. Os limites de espera de produção permanecem os configurados no banco.

## ADR-019 — Disponibilidade por sala e data

**Status:** Implementada para RF19 e RF20.

### Contrato e calendário

`GET /rooms/{room_id}/availability?date=AAAA-MM-DD` exige usuário ou administrador autenticado. O ID deve ser INTEGER positivo e a data é obrigatória, com validação de calendário e mensagem em português com exemplo. Parâmetros desconhecidos são rejeitados. Responde 200 com `room_id`, `date`, `timezone`, `is_active` e `free_intervals`; cada intervalo contém somente `start_at` e `end_at`, serializados em UTC. A data representa o calendário de `America/Fortaleza`, e o período consultado vai das 07:00 às 20:00 locais. Credenciais inválidas retornam 401; sala inexistente, 404; ID ou data inválidos, 422.

O resultado inclui todos os intervalos livres do dia inteiro, inclusive quando a data é passada ou o dia atual já começou. A consulta representa ocupação, não uma validação antecipada de criação: R2 e R3 continuam no cadastro. Por isso, intervalos menores que 30 minutos ou maiores que 4 horas não são descartados nem divididos artificialmente. O cliente escolhe um trecho e o cadastro aplica todas as regras.

### Cálculo e consistência

O serviço consulta sala e reservas em um único SELECT com LEFT OUTER JOIN, limitado à sala, status `active` e interseção com o horário de funcionamento. Isso preserva a sala quando não há reservas e mantém status e ocupação no mesmo snapshot sob READ COMMITTED. Nenhum responsável, ID de reserva ou dado de outro usuário é exposto. Reservas de todos os usuários bloqueiam os intervalos, pois a disponibilidade pertence à sala.

O cálculo ordena os períodos ocupados, recorta os limites de funcionamento e avança um cursor, emitindo as lacunas. Reservas adjacentes não criam um intervalo vazio. Períodos sobrepostos ou contidos são unidos defensivamente, embora a exclusion constraint já impeça sobreposição de reservas ativas válidas. Reservas canceladas, outras salas e outros dias não bloqueiam a consulta.

Uma sala inativa retorna 200 com `is_active: false` e lista vazia; uma sala ativa totalmente ocupada retorna lista vazia com `is_active: true`. Reservas existentes de salas inativas são preservadas. Usar o status explícito permite ao cliente distinguir as situações sem tratar uma sala existente como erro.

### Alternativas e trade-offs

Retornar 409 para salas inativas foi descartado em favor de uma resposta de consulta consistente com o estado administrativo. Exibir intervalos livres em uma sala inativa sugeriria horários utilizáveis para novas reservas. Consultas separadas de status e reservas poderiam misturar snapshots; foi adotada uma única leitura. Não foram adicionados cache, locks de escrita, dependências ou migrations. A disponibilidade é informativa: uma alteração posterior pode invalidar o horário mostrado, e somente a criação confirma a reserva sob os bloqueios e constraints existentes.

### Validação

Testes do cálculo cobrem dia vazio/cheio, lacunas, períodos fora de ordem, adjacência, recortes, sobreposição defensiva e lacunas curtas. Testes HTTP PostgreSQL cobrem os dois papéis, autenticação, IDs/datas inválidos e extremos, mensagens, UTC/fuso, privacidade, reservas canceladas/outras salas/dias e salas inativas sem alteração do histórico. Um teste com conexão independente modifica status e ocupação após o snapshot e verifica que a resposta não mistura os estados; a consulta seguinte vê a mudança. Outro percorre criação, cancelamento e desativação pelos endpoints e verifica a disponibilidade resultante.

## ADR-020 — Erros HTTP, proteção de entradas e limites operacionais

**Status:** Implementada e validada na revisão final.

### Problemas encontrados e decisão

O retorno padrão de validação podia ecoar valores recebidos, inclusive senhas curtas ou entradas inválidas, por meio de `input` e `ctx`. O formato passa a ser 422 com `detail` como lista contendo somente `loc`, `msg` e `type`. Mensagens comuns são traduzidas para português; mensagens de negócio existentes são preservadas sem o prefixo genérico `Value error`. Os schemas publicados no OpenAPI acompanham o formato redigido.

Erros HTTP de negócio mantêm `detail` textual, códigos e cabeçalhos originais, incluindo `WWW-Authenticate` e `Allow`. Falhas operacionais do banco usam 503 genérico; outros erros de persistência usam 500 genérico, sem SQL, parâmetros ou detalhes do driver no corpo. Um middleware contém exceções inesperadas antes de propagá-las ao servidor e registra apenas a classe da falha. Os handlers de persistência também não registram a mensagem completa da exceção. A aplicação continua sem modo debug.

O `sub` de JWT passa a exigir inteiro textual canônico entre 1 e 2147483647 antes da consulta ao banco. Isso evita que um token assinado com ID fora do INTEGER provoque erro de persistência em vez de 401. A URL do banco é excluída de repr/dump das configurações, mantendo o acesso explícito necessário à conexão. A chave JWT continua protegida por SecretStr. Não houve mudança de algoritmo, expiração, papéis ou regras R1 a R7.

Conexões da aplicação e do Alembic usam `DATABASE_CONNECT_TIMEOUT_SECONDS`, padrão 5, entre 1 e 60. Sessões da aplicação configuram `DATABASE_LOCK_TIMEOUT_MS`, padrão 5000, entre 1 e 60000. O Alembic não recebe o prazo de lock da aplicação para não impor o limite de requisições às migrations. Os erros temporários continuam sem repetição automática; um limite técnico de espera não altera as antecedências de negócio.

### Alternativas e trade-offs

Trocar todo o envelope por uma nova estrutura quebraria os contratos existentes. Redigir apenas campos chamados password seria frágil diante de dados aninhados, tokens ou um corpo inválido inteiro; todos os inputs/contextos são removidos. Mensagens genéricas em 500/503 reduzem o diagnóstico exposto ao cliente; a classe da falha continua disponível no log, e observabilidade detalhada fica como melhoria opcional. Não foram atualizadas versões de dependências nem introduzido um framework de erros. Os prazos são defaults operacionais ajustáveis, sem promessa de duração máxima total da requisição.

### Validação

Testes HTTP verificam mensagens, redação de senhas/entradas, JSON malformado, 404/405, cabeçalhos, erros de banco/inesperados e rejeição de JWT fora do intervalo antes de acessar o banco. Testes de configuração cobrem URL com senha codificada, exclusão de segredos, overrides e limites. Incluídos testes permanentes do schema de login. Suíte completa com 380 testes e fluxo HTTP real na API Docker; não foram provocadas todas as classes de falha transitória nem realizados testes de carga.

## ADR-021 — Execução completa do backend pelo Docker Compose

**Status:** Implementada e validada em ambiente local. A exigência de `.env` e de chave JWT preenchida no Compose foi substituída pela ADR-027.

### Decisão e configuração

Adicionar imagem `python:3.12-slim` com as dependências versionadas existentes, código, Alembic e usuário de sistema UID 10001. `.dockerignore` exclui `.env`, venv, caches e testes. O serviço backend depende da saúde do PostgreSQL, aplica `alembic upgrade head` e inicia Uvicorn sem reload. Seu health check consulta a raiz HTTP; o banco mantém seu próprio check. Nenhum segredo é copiado para a imagem ou definido como argumento de build.

O Compose fornece a configuração por ambiente. `DATABASE_HOST=db` e `DATABASE_PORT=5432` substituem apenas os componentes de host/porta por meio do objeto URL do SQLAlchemy, preservando credenciais codificadas e demais parâmetros. API local e Alembic compartilham a mesma propriedade de conexão. Sem overrides, `DATABASE_URL` continua sendo a fonte usada pelo ambiente virtual.

Publicar somente em 127.0.0.1 com `POSTGRES_PORT` padrão 55439 e `API_PORT` padrão 8000. A porta externa do banco deve ser mantida consistente com a URL do host. Na revisão, 55439 voltou a estar disponível e foi publicada sem override temporário. Como 8000 já estava ocupada, apenas o `.env` local recebeu `API_PORT=8001`; o serviço existente nessa porta foi preservado. Não foram alteradas as credenciais nem a chave JWT.

### Alternativas e trade-offs

Manter somente o banco no Compose exigiria preparação manual da API; a imagem permite validar o conjunto. Interpolar credenciais diretamente em uma URL no YAML poderia quebrar senhas com caracteres especiais; os componentes são preservados pelo parser. A inicialização com migrations é simples para uma única instância; réplicas devem executar migrations de forma coordenada antes de subir as APIs. A imagem base recebe patches da linha 3.12 ao ser reconstruída; a lista de dependências existente foi preservada, sem uma atualização geral de bibliotecas nesta revisão. Credenciais de exemplo continuam exclusivas de desenvolvimento.

### Validação e efeitos no ambiente

Build da imagem concluído, API e banco saudáveis, processo da API sem root, `pip check` sem dependências quebradas no host e container, `alembic current` em 0003 e `alembic check` sem operações novas. Confirmados READ COMMITTED, timezone America/Fortaleza e lock_timeout 5s na conexão real. O schema de uso da API está atualizado para a revisão existente 0003; nenhuma nova migration foi criada nem antigas migrations de versão foram reescritas. O teste HTTP criou contas/sala/reserva identificadas por UUID e removeu exclusivamente seus dados ao final, preservando os demais registros e o volume. Os serviços permanecem disponíveis para a desenvolvedora.

## ADR-022 — Autenticação do frontend por rotas Next.js e cookie HttpOnly

**Status:** Implementada e validada por HTTP local.

### Contexto e decisão

Implementar login e cadastro reais mantendo as telas aprovadas. A raiz e `/login` mostram o login; `/cadastro` cria a conta pela API e apresenta confirmação com link para entrar. O Next.js atua como intermediário apenas nos endpoints de autenticação, sem alterar os contratos nem a autorização do FastAPI.

O JWT recebido do backend é armazenado em cookie HttpOnly, SameSite=Lax, Path=/ e Secure em produção, com expiração lida do token recém-emitido. A leitura do payload define somente a validade do cookie; não substitui validação de assinatura ou autorização. A agenda consulta `/auth/me` no servidor a cada acesso, sem cache, e redireciona sessões ausentes/inválidas. Logout apaga o cookie. O token não aparece no JSON do login ao navegador nem em localStorage.

POSTs exigem Origin correspondente ao protocolo e Host recebidos, inclusive no login e logout. A URL interna pode ser normalizada pelo Next.js; por isso o Host da requisição define a origem externa. Em produção, o proxy deve preservar o Host original e informar corretamente o protocolo HTTPS. Respostas de autenticação usam Cache-Control: no-store. Chamadas ao FastAPI possuem timeout, não seguem redirecionamentos e usam URL exclusiva do servidor via API_BASE_URL; o padrão 8001 corresponde ao ambiente local atual.

### Alternativas e trade-offs

Chamar a API diretamente do navegador exigiria CORS e exporia o Bearer token ao JavaScript. O intermediário mantém credenciais de sessão fora do JavaScript e evita mudanças no backend, ao custo de uma chamada adicional e da necessidade de executar o servidor Next.js. Uma biblioteca de autenticação e um armazenamento adicional de sessões seriam complexidade desnecessária neste incremento. HttpOnly reduz exposição do token, mas não dispensa controles contra XSS. Logout local não revoga o JWT antes de sua expiração; revogação e renovação não fazem parte do contrato existente.

O cadastro não autentica automaticamente. Regras e validações permanecem no backend; a interface antecipa apenas restrições já previstas nos schemas. A autenticação real não torna os dados fictícios da agenda reais: CRUD de salas e reservas segue pendente de integração.

## ADR-023 — Calendário por consultas diárias de disponibilidade

**Status:** Implementada; contratos e integração HTTP validados localmente. Revisão visual pendente.

### Decisão

Reutilizar o contrato autenticado de listagem de salas e disponibilidade diária, sem novos endpoints no FastAPI. As rotas Next.js encaminham exclusivamente leituras de salas usando o cookie HttpOnly existente e respostas no-store. Não há proxy genérico de destinos fornecidos pelo cliente.

O calendário consulta as datas visíveis e a data selecionada com no máximo quatro requisições simultâneas. Consultas antigas são abortadas ao trocar de sala/período. A seleção dentro do mesmo conjunto de datas aproveita as leituras já carregadas; Atualizar dados solicita novas leituras. Erros ficam distintos de horários livres. Salas inativas continuam visíveis, com a indisponibilidade administrativa explícita.

Os períodos ocupados são o complemento dos intervalos livres dentro de 07h–20h no fuso documentado America/Fortaleza (UTC−3). Não se consultam nem inferem identidades, quantidade ou detalhes de reservas privadas. Intervalos adjacentes podem aparecer como um único período ocupado. O calendário mensal resume disponibilidade; as visões diária/semanal listam intervalos livres, sem posicionamento proporcional em uma grade de horas. Não se afirma disponibilidade no instante atual com base no status administrativo da sala.

### Trade-offs

Reutilizar a API evita ampliar o backend neste incremento, mas demanda até 42 leituras para uma grade mensal, mais uma se a data selecionada estiver fora dela. As respostas são snapshots diários independentes, sem consistência transacional de todo o mês. A concorrência limitada reduz pressão; não introduz cache de disponibilidade. Um endpoint de período seria alternativa futura se medições justificarem essa mudança. A consulta continua informativa: a criação deverá revalidar as regras transacionalmente no backend. Dados e ações demonstrativos de reservas foram retirados enquanto sua integração permanece pendente.

## ADR-024 — Fluxo de reservas no frontend com validação final na API

**Status:** Implementada; build e integração HTTP local validados. Roteiro visual pendente.

### Decisão e justificativa

Estender o intermediário autenticado existente para listagem, criação e cancelamento de reservas, preservando o contrato FastAPI, JWT HttpOnly, no-store e verificação de Origin em POST/PATCH. O proxy de salas foi consolidado em backend-proxy para compartilhar autenticação, tratamento de falhas e encaminhamento, sem permitir destinos arbitrários fornecidos pelo navegador.

O formulário converte data e horário para o offset documentado de Teresina (UTC−3), sem depender do fuso do computador. A interface antecipa duração/expediente e impede envios duplicados enquanto uma requisição está pendente. A API continua decidindo permissões, antecedência, conflitos, limite de futuras, horário passado e inatividade, inclusive sob concorrência. Cancelamento usa confirmação em dialog nativo; registros cancelados continuam visíveis. Listagem paginada com dez itens; filtros aparecem apenas para administradores, e o backend permanece responsável por impor a visibilidade.

### Trade-offs e limites

O relógio do cliente apenas orienta a disponibilidade do botão Cancelar; a regra é revalidada pelo relógio do backend. Atualizações de lista/calendário são feitas após respostas bem-sucedidas, sem atualização otimista de dados persistidos. Erros de rede/timeout em gravações têm resultado potencialmente incerto: a interface orienta atualizar a lista antes de repetir, sem retry automático. Não foi adicionada idempotência a contratos existentes. O smoke test usa recursos nativos do Node, sem dependências novas, e pode verificar leitura autenticada com credenciais de teste fornecidas por ambiente. Não substitui testes de negócio ou interação no navegador. Administração de salas segue no Swagger até seu próximo incremento de interface.

## ADR-025 — Gestão de papéis de usuário via API, complementando a ADR-011

**Status:** Implementada e validada.

### Decisão e justificativa

A ADR-011 deixou a promoção para `admin` restrita ao comando local `create-admin`, rejeitando explicitamente um endpoint público de troca de papel por risco de elevação indevida de privilégios. Esta ADR não reverte aquela restrição, mas a complementa: o comando local continua sendo o único caminho de *bootstrap* (criar o primeiro administrador quando não existe nenhum). A partir daí, administradores já autenticados passam a gerenciar os papéis dos demais usuários por `GET /users` e `PATCH /users/{id}/role`, ambos exclusivos de `require_admin` — não há elevação de um usuário comum para admin sem que um admin existente já autorize a ação.

Duas salvaguardas de negócio, não documentadas nos RFs originais (RF03 só define a existência dos dois papéis), foram adicionadas para evitar que o sistema fique sem nenhum administrador: um admin não pode alterar o próprio papel (`SelfRoleChangeError`, 409), e o último admin restante não pode ser rebaixado (`LastAdminError`, 409). A segunda proteção só é alcançável sob concorrência real — em qualquer chamada sequencial isolada, a primeira salvaguarda já impede esse estado — por isso seu teste usa duas transações PostgreSQL genuínas, no mesmo estilo da ADR-016.

A consulta de `update_user_role` bloqueia, em uma única query ordenada por ID, o usuário-alvo e todas as linhas com papel `admin`, replicando a ordem única de bloqueio da ADR-016 para evitar deadlock entre dois rebaixamentos concorrentes que tentassem travar as mesmas linhas em ordens diferentes.

### Alternativas consideradas

- Manter a restrição total da ADR-011 e não expor gestão de papéis via API: descartada porque o produto pede explicitamente essa funcionalidade administrativa.
- Permitir que o próprio admin se rebaixe, contanto que outro admin exista: descartada por simplicidade; o bloqueio incondicional de autorrebaixamento é mais simples de explicar e testar do que uma contagem condicional no mesmo request.

### Trade-offs

Não há reativação de uma promoção por engano além de outro admin reverter manualmente — não existe histórico/auditoria de mudança de papel nesta entrega. `GET /users` não pagina (lista completa); aceitável para o volume esperado de usuários do desafio, no mesmo raciocínio já registrado para `GET /rooms` na ADR-013.

## ADR-026 — Disponibilidade e conflitos no modal de nova reserva

**Status:** Implementada; validada por testes unitários e roteiro automatizado no navegador.

### Contexto

O modal só informava um conflito depois do envio, com o texto da API. As respostas 409 também cobrem limite de reservas e sala inativa, sem um código que as diferencie.

### Decisão e justificativa

- Reutilizar `GET /rooms/{room_id}/availability` para a linha do tempo e para detectar conflitos antes do envio. A resposta já omite dados pessoais; os ocupados são o complemento dos livres. Nenhum endpoint, atributo ou migration foi criado.
- Consultar ao abrir o modal, ao trocar sala ou data, pelo botão Atualizar e após um 409. Mudar o horário reavalia os dados já consultados, sem nova requisição. Respostas de outra sala/data são descartadas.
- Após um 409, consultar a disponibilidade novamente: havendo sobreposição, mostrar "Horário indisponível"; caso contrário, mostrar a mensagem da API.
- Antecipar na interface duração, expediente, horário passado e sobreposição, em funções puras (`checkPeriod`, `overlaps`). Falha na consulta não bloqueia o envio: o backend continua sendo a fonte de verdade.

### Alternativas consideradas

- Comparar o texto da mensagem de conflito: acopla a interface à redação do backend.
- Adicionar um código de erro à API: mais preciso, porém altera o contrato; reavaliar se outro cliente precisar distinguir os casos.
- Biblioteca de componentes ou seletor de salas customizado: o `<dialog>` e o `<select>` nativos já oferecem teclado e leitores de tela.

### Trade-offs

A disponibilidade é uma fotografia e pode ficar desatualizada. Reservas adjacentes aparecem como um único bloco. Horários já decorridos do dia atual continuam em verde, pois a API descreve o dia inteiro; a validação de horário passado impede o envio. As constantes das regras existem no backend e no frontend e precisam mudar juntas. Se o limite de reservas e uma sobreposição ocorrerem ao mesmo tempo, a interface prioriza o conflito de horário.

### ADR-027 — Redesign das telas com identidade verde pontual

#### Contexto

O verde predominava em fundos, bordas, textos e botões, o que reduzia o contraste e fazia a cor perder significado. As telas tinham slogans, ilustrações e cartões grandes que afastavam as informações usadas no dia a dia. A estrutura dos modais e o menu de conta já estavam aprovados e não deveriam mudar.

#### Decisão

- Base neutra, com o verde da marca na barra lateral, na ação principal e no foco.
- Cores semânticas: verde para disponível/ativa, âmbar para marcada/ocupada, vermelho para cancelada e ações destrutivas, azul para links e cinza para inativo. O status sempre traz texto, nunca apenas cor.
- Tokens em `styles/tokens.css` e componentes de botão, campo, badge e faixa do dia em `styles/components.css`.
- Salas e Reservas em tabelas que viram cartões em telas estreitas.
- Agenda com resumo (agora, ocupação de hoje e próxima reserva) e destaque apenas para os dias ocupados.
- O status `active` é exibido como "Marcada". Reservas passadas continuam "Marcada", esmaecidas; nenhum status novo foi criado e a API não mudou.
- Os modais e o menu de conta receberam somente mudanças de cor.

#### Justificativa

Priorizar a informação operacional e dar significado às cores, sem alterar regras de negócio, contratos da API ou banco de dados.

#### Alternativas consideradas

- Biblioteca de componentes: adicionaria dependência e exigiria refazer os modais.
- Endpoint de "próximas reservas" ou de disponibilidade de todas as salas: reduziria requisições, mas mudaria a API por motivo apenas visual.
- Fonte nova (Instrument Sans, prevista na proposta): descartada porque mudaria a tipografia dos modais.

#### Trade-offs

- A tela Salas faz uma consulta de disponibilidade por sala ativa.
- Para usuários comuns, que não podem filtrar a listagem, as próximas reservas são obtidas com até duas consultas (primeira e última página de 100 itens).
- Os botões das telas (`.btn`) e os dos modais (`.primary-button`/`.outline-button`) são classes separadas, para não alterar o tamanho dos botões dos modais.

## ADR-027 — `docker compose up` sem preparação prévia

**Status:** Implementada e validada em uma cópia limpa do repositório, sem `.env`.

### Contexto

O enunciado exige que `docker compose up` suba a aplicação e o banco. Pela ADR-021, o Compose exigia `.env` com credenciais e `JWT_SECRET_KEY` preenchida, e gerar a chave pedia um ambiente virtual Python. Numa máquina limpa, `docker compose up` falhava antes de subir os serviços.

### Decisão

- As variáveis do banco no Compose passam a ter valores padrão iguais aos de `.env.example`, que já eram públicos e exclusivos de desenvolvimento. Um `.env` existente continua tendo prioridade.
- A configuração aceita `JWT_SECRET_KEY_FILE`, usado somente quando `JWT_SECRET_KEY` estiver ausente ou vazia. `JWT_SECRET_KEY` informada diretamente continua com prioridade, e as validações (mínimo de 32 caracteres) valem para os dois caminhos.
- No container, se não houver chave nem arquivo, o comando de inicialização gera uma chave com `secrets.token_urlsafe(32)` e a grava, com `umask 077`, em `/app/data/jwt_secret_key`, no volume `backend_data`. O Compose define `JWT_SECRET_KEY_FILE` com esse caminho.
- A geração fica no `CMD` do Dockerfile, e não em um script `.sh`, para evitar quebra por conversão de fim de linha (CRLF) em clones no Windows.

### Justificativa

Mantém a regra da ADR-010: nenhuma chave padrão no repositório ou na imagem. Como o arquivo fica num volume e a configuração o lê, a mesma chave vale para a API, para `alembic` e para `app.cli` executados com `docker compose exec`, e os tokens continuam válidos depois de reiniciar o container.

### Alternativas consideradas

- **Chave fixa de desenvolvimento no `docker-compose.yml`**: mais simples, mas distribui um segredo conhecido e contraria a ADR-010.
- **Gerar a chave só na memória do processo da API**: foi testada e descartada, porque comandos executados com `docker compose exec` não recebiam a chave e falhavam ao carregar a configuração, e os tokens deixavam de valer a cada reinício.
- **Manter o `.env` obrigatório**: preserva o comportamento anterior, mas não atende ao requisito de subir em máquina limpa.

### Trade-offs

A chave gerada fica em um volume Docker. Quem acessa o Docker do host consegue lê-la, assim como já consegue ler o banco. Remover os volumes gera uma chave nova e invalida os tokens. As credenciais padrão do banco servem só para desenvolvimento local, e o banco continua publicado apenas em `127.0.0.1`. A execução pelo ambiente virtual não muda: `JWT_SECRET_KEY` continua obrigatória no `.env`.

## ADR-028 — Tour de primeiro acesso no frontend

**Status:** Aceita

### Contexto

Novos usuários precisam conhecer as funções principais sem um manual. O tour é apenas de apresentação: não altera regras de negócio nem dados.

### Decisão

- Usar o **driver.js 1.14.0** (versão fixa) para overlay, destaque, posicionamento do popover e teclado.
- Centralizar as etapas em `frontend/lib/onboarding.ts`, filtradas pelo papel, e localizar os elementos por atributos `data-tour`.
- Registrar a conclusão ou dispensa em `localStorage`, na chave `sala-livre:onboarding:v1:<id do usuário>`.
- Omitir do tour, e da contagem, os elementos que não estiverem na tela.

### Justificativa

A biblioteca tem licença MIT, não tem dependências e não depende da versão do React. O estado do tour é uma preferência de interface: perdê-lo só faz o convite reaparecer, o que não justifica coluna, migration e endpoint.

### Alternativas consideradas

- **react-joyride 3.2.0**: integrada ao React e compatível com a versão 19, mas com dez dependências.
- **shepherd.js 16.0.0**: licença AGPL-3.0, restritiva demais para este projeto.
- **Componente próprio**: exigiria reimplementar posicionamento, foco e teclado.
- **Persistência no banco**: lembraria o estado em qualquer aparelho, ao custo de alterar o backend.

### Trade-offs

- O convite reaparece em outro navegador ou aparelho e após limpar os dados do navegador. Contas já existentes também o veem uma vez.
- Se o banco for recriado, um ID pode se repetir e o novo usuário não verá o convite naquele navegador.
- O driver.js manipula o DOM fora do React; o componente destrói o tour ao desmontar.
- Em telas de até 900 px, as células do mês encolhem enquanto o calendário está destacado, para o popover não cobri-lo.
- Omitir a etapa do painel de controle é só apresentação: quem protege o painel continua sendo o backend.

## ADR-029 — Publicação em planos gratuitos (Vercel, Render e Neon)

### Contexto

O desafio lista o deploy público como bônus opcional. A aplicação precisava ficar acessível aos avaliadores sem custo de hospedagem.

### Decisão

Frontend Next.js na Vercel, backend FastAPI no Render e PostgreSQL no Neon, todos em planos gratuitos. O frontend chama o backend pelo servidor, com `API_BASE_URL`; nenhuma credencial ou configuração de produção é versionada no repositório.

### Justificativa

O motivo registrado é publicar o projeto sem custo de hospedagem. A divisão segue a estrutura do monorepo: cada plataforma recebe uma das partes já existentes (frontend, backend e banco), sem mudanças no código da aplicação. O banco de produção precisa aceitar a extensão `btree_gist`, exigida pela migration `0003` da R1.

### Trade-offs

- O serviço gratuito do Render é suspenso após cerca de 15 minutos sem uso. A primeira requisição seguinte espera a reinicialização (cold start), que levou cerca de 44 segundos em uma medição de 11/12/2026.
- O proxy do frontend encerra chamadas ao backend após 8 segundos e responde 503. Durante o cold start, a aplicação pode exibir esse erro até a API voltar.
- Não há garantia de disponibilidade nem monitoramento.
- As configurações das plataformas (variáveis, comandos de build e start) ficam fora do repositório.

## Decisões pendentes

Nenhuma decisão obrigatória do backend permanece pendente nesta revisão. Observabilidade, CI e seed continuam opcionais e não implementados; deploy público e frontend foram entregues como bônus. Ajustes de limites sob carga e coordenação de migrations para múltiplas réplicas dependem de um cenário de operação além desta entrega local.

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
