# Backlog de Desenvolvimento — Sala Livre

## 1. Objetivo

Organizar e acompanhar as atividades necessárias para o desenvolvimento do sistema, garantindo a rastreabilidade dos requisitos e a priorização das funcionalidades obrigatórias.

## 2. Prioridades

- P0 — Obrigatório e crítico.
- P1 — Obrigatório.
- P2 — Complementar.
- P3 — Opcional.

## 3. Planejamento

### Fase 01 — Planejamento e documentação

Prioridade: P0

- [x] Analisar os requisitos do desafio.
- [x] Definir a estrutura Monorepo.
- [x] Definir a proposta inicial da stack tecnológica.
- [x] Definir a estratégia inicial de utilização de agentes.
- [x] Consolidar a documentação de requisitos.
- [x] Documentar a modelagem de dados aprovada em `docs/database.md`.
- [x] Alinhar os modelos e o schema com os atributos aprovados.
- [x] Validar a arquitetura proposta para o backend.
- [x] Definir os contratos dos endpoints obrigatórios.
- [x] Definir as estratégias de concorrência.

### Fase 02 — Configuração do ambiente

Prioridade: P0

- [x] Verificar as ferramentas instaladas.
- [x] Inicializar o repositório Git.
- [x] Criar os diretórios do Monorepo.
- [x] Criar o ambiente virtual Python.
- [x] Ativar o ambiente virtual.
- [x] Configurar o arquivo `.gitignore`.
- [x] Consolidar os arquivos de instruções dos agentes.
- [x] Instalar as dependências do backend.
- [x] Gerar o arquivo de dependências.
- [x] Inicializar a aplicação FastAPI.
- [x] Configurar o PostgreSQL.
- [x] Configurar o Docker Compose.
- [x] Configurar as variáveis de ambiente.
- [x] Configurar o SQLAlchemy.
- [x] Configurar o Alembic.
- [x] Validar a execução inicial da aplicação.
- [x] Realizar o primeiro commit.

### Fase 03 — Autenticação e autorização

Prioridade: P0

- [x] Implementar a entidade de usuários.
- [x] Criar a migration de usuários.
- [x] Implementar o cadastro de usuários.
- [x] Implementar hash de senhas com Argon2id.
- [x] Documentar o endpoint de cadastro no OpenAPI/Swagger, incluindo respostas 201, 409 e 422.
- [x] Implementar e executar testes de schemas de cadastro, hash, serviço e endpoint de cadastro.
- [x] Implementar o schema de entrada do login (`UserLogin`), com verificações diretas de validação.
- [x] Criar testes automatizados permanentes para o schema de login.
- [x] Implementar e testar a verificação de credenciais no serviço de autenticação.
- [x] Implementar e documentar `POST /auth/login` com respostas 200, 401 e 422 e testes HTTP.
- [x] Implementar autenticação.
- [x] Identificar o usuário pelo Bearer token e proteger `GET /auth/me`, com testes HTTP.
- [x] Configurar chave secreta, algoritmo HS256 e expiração do JWT, com testes de configuração.
- [x] Implementar e testar a geração do JWT com `sub`, `iat` e `exp`.
- [x] Implementar geração e validação de JWT.
- [x] Implementar a dependência de controle de papéis (`require_admin`), com testes.
- [x] Definir e implementar o provisionamento de administradores por comando local, com testes.
- [x] Impedir elevação indevida de privilégios pelo cadastro público e promoção automática no provisionamento.
- [x] Implementar testes de autenticação e autorização.

Validação do cadastro: 29 testes passaram na execução conjunta de `test_auth_api.py`, `test_auth_service.py`, `test_security.py` e `test_user_schemas.py`. O schema de login foi verificado diretamente quanto à normalização do e-mail, preservação da senha, omissão da senha em `repr` e rejeição de entradas inválidas; essas verificações ainda não estão em um arquivo de testes. Login HTTP, JWT e autorização permanecem pendentes. O cadastro público rejeita o campo `role` e o serviço atribui `user`; a validação de permissões nas rotas ainda não foi implementada.

Validação incremental das credenciais: após adicionar `authenticate_user`, a execução dos mesmos quatro arquivos totalizou 32 testes aprovados. Os três novos casos verificam credenciais válidas, senha incorreta (incluindo a importância dos espaços) e e-mail inexistente. O sucesso também verifica a normalização do e-mail pelo schema. Falhas retornam a mesma exceção e mensagem; um hash fictício é verificado quando o usuário não existe para reduzir diferenças de tempo entre as tentativas, sem garantia de tempo constante. O serviço ainda não emite tokens nem está exposto em um endpoint de login.

Validação da configuração JWT: nove testes verificam defaults, ocultação da chave, chave obrigatória, rejeição de chaves curtas, algoritmos não permitidos, expiração inválida e expiração configurável. A execução da suíte completa totalizou 55 testes aprovados, incluindo integração PostgreSQL. Emissão e validação de tokens permanecem pendentes; detalhes da configuração estão na ADR-010.

Validação da geração JWT: quatro novos testes verificam os campos emitidos, prazo configurado de expiração, assinatura com a chave correta, uso de HS256 e rejeição pela biblioteca de um token expirado. A suíte completa totalizou 59 testes aprovados, incluindo PostgreSQL. `create_access_token` está implementada, mas ainda não há endpoint de login ou função da aplicação para validar tokens recebidos.

Validação de tokens recebidos: `decode_access_token` exige `sub`, `iat` e `exp`, verifica assinatura e algoritmo configurados, rejeita tokens expirados ou emitidos no futuro e converte o identificador textual em inteiro. Quinze novos casos cobrem sucesso, campos ausentes, identificadores inválidos e falhas de assinatura, algoritmo, tempo e formato. A suíte completa totalizou 74 testes aprovados, incluindo PostgreSQL. A função não consulta usuários no banco; sua integração com a identificação do usuário autenticado e com rotas protegidas permanece pendente.

Validação do login HTTP: sete novos casos verificam a emissão de um JWT válido para o usuário cadastrado, normalização do e-mail, preservação da senha, respostas 401 para senha incorreta e e-mail inexistente e respostas 422 para dados inválidos. A resposta contém apenas `access_token` e `token_type` e orienta o cliente a não armazená-la em cache. A suíte completa totalizou 81 testes aprovados, incluindo PostgreSQL. A identificação do usuário por Bearer token e a proteção de rotas ainda estão pendentes; por isso a autenticação como um todo permanece aberta.

Validação da identificação do usuário: `get_current_user` lê o Bearer token, valida o JWT e consulta o usuário no PostgreSQL. `GET /auth/me` retorna somente os campos de `UserResponse`. Nove novos casos cobrem sucesso, cabeçalho ausente ou inválido, assinatura alterada, expiração, usuário inexistente e usuário removido após a emissão. A suíte completa totalizou 90 testes aprovados. A rota protegida e o esquema HTTP Bearer estão documentados no OpenAPI; controle de papéis e provisionamento de administradores continuam pendentes.

Validação da autorização por papel: `require_admin` depende de `get_current_user` e consulta o papel atual retornado do banco, liberando `admin` e rejeitando `user` com 403. Cinco novos casos HTTP, usando uma rota criada somente na aplicação de testes, cobrem acesso administrativo, bloqueio de usuário comum, ausência ou invalidade de token e perda da permissão após mudança de papel com o mesmo token. A suíte completa totalizou 95 testes aprovados, incluindo PostgreSQL. Nenhuma rota administrativa de produção foi criada neste incremento; a dependência será aplicada às operações de salas. O provisionamento de administradores continua pendente.

Validação do provisionamento: `python -m app.cli create-admin` recebe nome e e-mail por argumentos e solicita a senha duas vezes com entrada oculta. A criação de `admin` reutiliza a persistência transacional e o hash Argon2id do cadastro, mas o endpoint público continua fixando o papel `user`. O comando rejeita e-mails já cadastrados sem alterar o papel nem a senha de contas existentes. Nove novos testes cobrem sucesso com login, senhas divergentes, entradas inválidas, duplicidade, interrupção da entrada, ausência de entrada oculta e falha de banco sem exposição de detalhes. A suíte completa totalizou 104 testes aprovados, incluindo PostgreSQL. Nenhum administrador foi criado no banco de uso da aplicação durante esta etapa. Os testes dedicados do schema de login e o registro consolidado das contribuições de IA ainda estão pendentes.

### Fase 04 — Gerenciamento de salas

Prioridade: P1

- [x] Implementar a entidade de salas.
- [x] Criar a migration de salas.
- [x] Definir o contrato inicial de `POST /rooms`, restrito a administradores e com sala inicialmente ativa.
- [x] Implementar `RoomCreate` e `RoomResponse` e executar testes de validação e serialização.
- [x] Implementar o serviço `create_room` e testar persistência e rollback no PostgreSQL.
- [x] Implementar cadastro de salas.
- [x] Proteger `POST /rooms` com `require_admin` e documentar respostas 201, 401, 403 e 422.
- [x] Implementar e executar testes HTTP do cadastro de salas.
- [x] Implementar edição de salas.
- [x] Implementar listagem de salas.
- [x] Implementar desativação de salas.
- [x] Implementar controle de permissões.
- [x] Implementar testes do gerenciamento de salas.

Contrato inicial de cadastro de salas: entrada com `name`, `capacity` e `location` obrigatórios e `number` opcional; resposta 201 com os dados persistidos, 401 para autenticação inválida, 403 para usuários sem papel administrativo e 422 para entradas inválidas. O estado inicial ativo será atribuído pela aplicação/banco, sem aceitar `is_active` no cadastro.

Validação dos schemas de salas: 28 testes de `test_room_schemas.py` passaram, sem acesso ao banco. A entrada rejeita campos extras, exige capacidade inteira positiva dentro do tipo INTEGER de 32 bits do PostgreSQL e valida os tamanhos documentados. Nome e localização têm espaços externos removidos antes da validação; o número preserva zeros à esquerda. `RoomResponse` serializa os atributos públicos do modelo, incluindo estado e timestamps. Serviço, endpoint, integração administrativa e testes HTTP ainda não foram implementados. A suíte completa não foi reexecutada neste incremento isolado dos schemas.

Validação do serviço de cadastro de salas: cinco novos casos PostgreSQL verificam persistência com número informado ou ausente, estado inicial ativo, timestamps com fuso, números repetidos permitidos, compatibilidade com a transação aberta por uma consulta de autenticação e reutilização da sessão após uma violação de constraint. O serviço confirma a transação com `commit`, executa `rollback` em falhas de persistência e carrega os dados gerados pelo banco com `refresh`. A execução conjunta de `test_room_service.py` e `test_room_schemas.py` totalizou 33 testes aprovados. Não foi criado endpoint neste incremento e a suíte completa não foi reexecutada. O cadastro de salas como funcionalidade HTTP permanece pendente.

Validação HTTP do cadastro de salas: `POST /rooms` está registrado na aplicação, exige `require_admin` e retorna `RoomResponse` com status 201. Onze novos casos verificam cadastro com ou sem número, persistência, campos de resposta e timestamps com fuso, rejeição de credenciais ausentes ou inválidas, bloqueio de usuários comuns, entradas inválidas sem gravação, números repetidos e contrato OpenAPI com HTTP Bearer. A suíte completa totalizou 148 testes aprovados, incluindo PostgreSQL. Edição, listagem e desativação de salas permanecem pendentes; o controle de permissões dessas operações será aplicado quando forem implementadas.

Validação da listagem de salas: `GET /rooms` exige autenticação e retorna salas ativas e inativas em ordem crescente de ID, usando `RoomResponse`. Sete novos casos cobrem os dois papéis, lista vazia, ordenação, campos públicos, autenticação e OpenAPI. A suíte completa totalizou 155 testes aprovados, incluindo PostgreSQL. A execução usou temporariamente `127.0.0.1:15432`, pois a porta 55439 está em uma faixa reservada pelo Windows; a configuração versionada foi preservada. Edição e desativação permanecem pendentes.

Validação da edição de salas: `PUT /rooms/{room_id}` exige administrador, reutiliza o contrato de entrada do cadastro e preserva o status da sala. Sala inexistente retorna 404; dados ou IDs inválidos retornam 422. O número omitido ou nulo remove seu valor anterior. Vinte e dois novos casos cobrem atualização e persistência, salas ativas/inativas, timestamps, permissões, validação, OpenAPI e recuperação da sessão após rollback. A suíte completa totalizou 177 testes aprovados, incluindo PostgreSQL na porta temporária 15432. Desativação e sua validação permanecem pendentes.

Validação da desativação de salas: `PATCH /rooms/{room_id}/deactivate` exige administrador e retorna a sala inativa com 200, sem excluir a sala ou alterar suas reservas. A operação repetida mantém o estado e retorna 200. Quatorze novos casos cobrem persistência, preservação dos dados da sala e de todos os campos das reservas ativas/canceladas, operação repetida, listagem após desativação, permissões, sala inexistente, IDs inválidos, OpenAPI e rollback. A suíte completa totalizou 191 testes aprovados, incluindo PostgreSQL na porta temporária 15432. A Fase 04 está concluída; a regra R7 e o protocolo de concorrência com a criação de reservas permanecem pendentes na Fase 05.

### Fase 05 — Gerenciamento de reservas

Prioridade: P0

- [x] Implementar a entidade de reservas.
- [x] Criar a migration de reservas.
- [x] Implementar criação de reservas.
- [x] Implementar prevenção de sobreposição de horários.
- [x] Implementar controle de concorrência da criação e da desativação de salas.
- [x] Implementar validação de horários passados.
- [x] Implementar validação de duração.
- [x] Implementar validação do horário de funcionamento.
- [x] Implementar limite de reservas futuras por usuário.
- [x] Implementar restrição de reservas em salas inativas.
- [x] Implementar testes de criação, migrations e concorrência para R1, R2, R3, R4, R5 e R7.
- [x] Implementar listagem de reservas.
- [x] Implementar filtros administrativos.
- [x] Implementar paginação.
- [x] Aplicar e testar o escopo de acesso na listagem, inclusive no total da página.
- [x] Implementar cancelamento de reservas.
- [x] Implementar validação da antecedência de cancelamento.
- [x] Implementar controle de permissões.
- [x] Implementar testes das regras de negócio.

Validação da criação de reservas: `POST /reservations` cria reservas do usuário autenticado, incluindo administradores, com validações temporais, conflito de agenda, limite de três futuras e rejeição de salas inativas. A revisão 0003 adiciona exclusion constraint GiST e índice parcial. Os serviços usam READ COMMITTED, bloqueios usuário → sala e relógio do banco após a espera. A suíte completa totalizou 243 testes aprovados, incluindo 52 novos casos e oito testes de concorrência/bloqueios com conexões PostgreSQL independentes. O teste de timeout é real; os demais SQLSTATE transitórios são tratados, mas não foram todos provocados. Listagem, cancelamento, R6 e disponibilidade seguem pendentes. A migration foi validada em schemas isolados, sem atualizar a revisão do schema de uso da aplicação.

Validação da listagem de reservas: `GET /reservations` retorna página com `items`, `total`, `page` e `page_size`, ordenada por início e ID. Usuários comuns veem apenas suas reservas; administradores consultam todas e combinam filtros por sala, usuário e datas inclusivas no fuso de negócio. Os filtros selecionam reservas que intersectam o período. As mensagens de data da criação agora orientam o preenchimento em português, com exemplo e tratamento específico para fuso ausente. A suíte completa totalizou 281 testes aprovados, incluindo 38 novos casos de mensagens HTTP, privacidade, filtros, paginação, limites temporais e mudança de papel com o mesmo token. Nenhuma migration adicional. Cancelamento, R6 e disponibilidade permanecem pendentes.

Validação do cancelamento: `PATCH /reservations/{reservation_id}/cancel` preserva o registro, valida proprietário ou papel administrativo e exige pelo menos uma hora de antecedência após adquirir bloqueios na ordem solicitante → sala → reserva. A auditoria é persistida junto ao status e preservada em repetições autorizadas. A suíte completa totalizou 314 testes aprovados, incluindo 33 novos casos de HTTP, limite exato, offsets, concorrência, timeout, cache e rollback. Não há nova migration. A Fase 05 está concluída; a Fase 06 e as revisões finais de qualidade/execução permanecem pendentes.

### Fase 06 — Disponibilidade

Prioridade: P1

- [x] Definir o contrato do endpoint.
- [x] Consultar reservas ativas por sala e data.
- [x] Calcular os intervalos livres.
- [x] Tratar salas inativas.
- [x] Implementar o endpoint de disponibilidade.
- [x] Implementar testes de disponibilidade.

Validação da disponibilidade: `GET /rooms/{room_id}/availability?date=AAAA-MM-DD` exige autenticação e retorna os intervalos livres entre 07h e 20h locais, com status administrativo e instantes em UTC. Uma única consulta mantém status e ocupação no mesmo snapshot. Considera reservas ativas de todos os usuários, sem expor seus dados; salas inativas retornam lista vazia. A suíte completa passou com 350 testes; após fortalecer o teste de consistência concorrente, os 36 testes finais de disponibilidade também passaram. Sem novas migrations ou dependências. As funcionalidades obrigatórias estão implementadas; a revisão final de qualidade, documentação e execução permanece pendente.

### Fase 07 — Qualidade e segurança

Prioridade: P0

- [x] Revisar validações dos endpoints.
- [x] Padronizar respostas de erro.
- [x] Revisar códigos HTTP.
- [x] Revisar autenticação e autorização.
- [x] Revisar integridade referencial.
- [x] Revisar o controle de concorrência.
- [x] Validar os testes automatizados.
- [x] Revisar exposição de informações sensíveis.
- [x] Validar execução e reversão das migrations em schemas PostgreSQL isolados.

Revisão final: corrigido o eco de entradas/contexto em respostas 422, com mensagens em português e preservação de `detail`, status e cabeçalhos. JWT rejeita identificadores fora do INTEGER antes de consultar o banco. URL de conexão omitida de repr/dump e prazos operacionais validados. Incluídos testes permanentes do login e regressões de sigilo/erros. A suíte completa final totalizou **380 testes aprovados em 54,68 segundos**; `pip check` passou no host e no container. Revisadas três FKs NO ACTION e caminhos de índices para as consultas, sem benchmark de carga. Confirmados os protocolos de concorrência existentes. A revisão cobre o backend local do desafio, sem auditoria externa de dependências ou teste de invasão.

### Fase 08 — Funcionalidades complementares

Prioridade: P2/P3

- [ ] Implementar seed de dados.
- [ ] Implementar logs estruturados.
- [ ] Implementar health check.
- [ ] Implementar rate limiting no login.
- [ ] Avaliar necessidade de cache de disponibilidade.
- [ ] Configurar pipeline de integração contínua.
- [x] Publicar a aplicação (Vercel, Render e Neon).
- [x] Inicializar a aplicação frontend.
- [x] Implementar telas de login e cadastro com o design aprovado, conectadas à API, com sessão e logout.
- [x] Estender o mockup para agenda com calendário, salas e minhas reservas, mantendo dados demonstrativos explícitos.
- [x] Substituir os dados demonstrativos por listagem de salas e calendário de disponibilidade reais, com carregamento, erros e estado vazio.
- [x] Implementar interface mínima de autenticação e reservas, com criação, listagem paginada e cancelamento.
- [x] Integrar autenticação, salas, disponibilidade e operações de reservas do frontend ao backend.
- [x] Disponibilizar filtros administrativos de reservas no frontend.
- [x] Documentar retomada do ambiente e adicionar smoke test HTTP do frontend.
- [x] Implementar interface administrativa de cadastro, edição e desativação de salas.
- [ ] Revisar usabilidade e executar o roteiro manual completo no navegador.
- [x] Elaborar diagramas técnicos (`docs/diagrams/` e DER em `docs/database.md`).

### Fase 09 — Documentação e entrega

Prioridade: P0

- [x] Revisar a documentação dos endpoints.
- [x] Elaborar instruções de execução.
- [x] Elaborar instruções de execução dos testes.
- [x] Consolidar as decisões arquiteturais.
- [x] Documentar a estratégia de concorrência.
- [x] Documentar limitações e trade-offs.
- [x] Consolidar o registro das contribuições de IA documentadas.
- [x] Validar a execução por Docker Compose.
- [x] Revisar o histórico de commits.
- [x] Revisar o README.
- [x] Preparar os artefatos técnicos da entrega do backend.

Execução final validada com PostgreSQL em 127.0.0.1:55439 e API em 127.0.0.1:8001, pois a porta 8000 pertence a outro serviço preservado. O `.env` local recebeu somente API_PORT=8001. API e banco saudáveis; imagem sem segredos e processo UID 10001. Inicialização aplicou a revisão existente 0003; `alembic current/check` confirmou head e ausência de diferenças. O teste HTTP real percorreu cadastro, login, sala, reserva, listagem, disponibilidade, cancelamento e desativação; os registros de UUID temporário foram removidos. Nova verificação na imagem final confirmou redação de erros e OpenAPI. Histórico incremental revisado sem reescrita. Nenhum commit ou push realizado pela IA nesta revisão; a desenvolvedora mantém a revisão humana e a publicação da entrega.

## 4. Rastreabilidade das regras de negócio

| Regra | Implementação | Testes |
|---|---|---|
| R1 — Sobreposição e concorrência | Exclusion constraint e tratamento de conflito HTTP | Inserções concorrentes pelo serviço e diretas; adjacentes e canceladas permitidas |
| R2 — Horários passados | Relógio PostgreSQL após os bloqueios | HTTP e avanço do relógio durante espera real |
| R3 — Duração da reserva | CHECK e schema HTTP implementados | Limites de 30 minutos e 4 horas e valores inválidos |
| R4 — Horário de funcionamento | Validação no fuso America/Fortaleza | Limites 07:00/20:00, mesmo dia e offsets equivalentes |
| R5 — Limite de reservas | Bloqueio de usuário antes da contagem | Limite por papel, exclusões da contagem e duas criações simultâneas em salas diferentes |
| R6 — Antecedência de cancelamento | Autorização e relógio do banco após bloqueios, mínimo inclusivo de uma hora | Limite exato ±1 microssegundo, ambos os papéis, espera real, repetições e auditoria |
| R7 — Sala inativa | Bloqueio e releitura da sala em criação/desativação | Rejeição HTTP, cache antigo e concorrência nas duas ordens |

## 5. Critérios de conclusão

Uma atividade somente deverá ser considerada concluída quando:

- A implementação atender aos requisitos correspondentes.
- O código tiver sido revisado.
- Os testes relevantes tiverem sido executados, quando aplicável.
- A documentação tiver sido atualizada, quando necessário.
- Não existirem pendências críticas relacionadas à atividade.

## 6. Orientações para os agentes

Antes de iniciar uma atividade:

1. Consultar os requisitos.
2. Consultar a arquitetura e as decisões técnicas.
3. Identificar dependências e atividades relacionadas.
4. Respeitar o escopo solicitado.

Após concluir uma atividade:

1. Informar as alterações realizadas.
2. Informar os arquivos afetados.
3. Registrar os resultados dos testes.
4. Informar limitações e pendências.
5. Atualizar o backlog de acordo com o progresso efetivamente validado.

Nenhuma atividade deverá ser marcada como concluída sem evidências suficientes de sua execução.
