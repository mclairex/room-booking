# Sala Livre

Sistema de gerenciamento de reservas de salas de reunião, desenvolvido com foco na integridade dos dados, prevenção de conflitos de horários e controle de acesso.

## Tecnologias

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker
- Next.js, React, TypeScript e Tailwind CSS (frontend)

## Estrutura do projeto

O projeto utiliza uma estrutura Monorepo, mantendo backend, frontend e documentação em um único repositório.

## Documentação

- [Requisitos do sistema](docs/requirements.md)
- [Arquitetura de software](docs/architecture.md)
- [Modelagem de dados](docs/database.md)
- [Decisões técnicas](docs/decisions.md)
- [Backlog de desenvolvimento](docs/tasks.md)
- [Utilização de inteligência artificial](docs/ai-usage.md)

## Status

Backend com funcionalidades obrigatórias implementadas e revisão final validada. Cadastro, login JWT, identificação de usuários, autorização administrativa e provisionamento de administradores estão disponíveis. O gerenciamento de salas oferece cadastro, listagem, edição, desativação e disponibilidade por data. Reservas oferecem criação, listagem paginada com filtros administrativos e cancelamento. As regras R1 a R7 possuem testes, incluindo concorrência PostgreSQL. A suíte completa passou com 380 testes e o fluxo HTTP foi verificado na API executada pelo Docker Compose. O fluxo principal do frontend está integrado; a interface administrativa de salas e as demais funcionalidades opcionais permanecem pendentes.

O frontend abre o login no endereço principal e oferece cadastro em `/cadastro`, ambos conectados à API. A sessão usa cookie HttpOnly no Next.js; `/agenda` valida o usuário e oferece saída da conta. Salas, calendário de disponibilidade, criação, listagem paginada e cancelamento de reservas usam dados reais. Administradores também dispõem de filtros e cancelamento de reservas da equipe. A interface administrativa de cadastro/edição/desativação de salas permanece pendente; essas operações estão disponíveis no Swagger. As instruções de execução, retomada do ambiente e testes estão em [frontend/README.md](frontend/README.md).

## Execução local — Windows / PowerShell

Na raiz do repositório, com Python 3.12 e Docker Compose disponíveis:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
docker compose up -d db
```

Se `.env` ou o ambiente virtual já existirem, preserve-os e confira sua configuração. Os valores de `.env.example` são exclusivos para desenvolvimento local. Ao alterar as credenciais, mantenha `DATABASE_URL` consistente com `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_DB`. Em volumes existentes, alterar essas variáveis não troca automaticamente as credenciais do PostgreSQL.

Antes de iniciar a aplicação, configure `JWT_SECRET_KEY` no `.env` da raiz com uma chave aleatória de pelo menos 32 caracteres. Para gerar e gravar uma chave quando esse campo ainda estiver vazio, execute na raiz:

```powershell
.\backend\.venv\Scripts\python.exe -c "from pathlib import Path; from secrets import token_urlsafe; from dotenv import dotenv_values, set_key; p = Path('.env'); assert p.is_file(), 'Crie o .env primeiro'; assert not dotenv_values(p).get('JWT_SECRET_KEY'), 'Preserve a chave existente'; set_key(str(p), 'JWT_SECRET_KEY', token_urlsafe(32))"
```

Não versione nem compartilhe a chave real. `JWT_ALGORITHM` aceita somente `HS256`. `ACCESS_TOKEN_EXPIRE_MINUTES` deve ser positivo e tem valor inicial de 30 minutos. `POST /auth/login` recebe e-mail e senha em JSON e retorna `access_token` e `token_type` (`bearer`). Credenciais inválidas retornam 401; entradas inválidas retornam 422. O cadastro está em `POST /auth/register`. `GET /auth/me` exige `Authorization: Bearer <token>` e retorna os dados públicos do usuário; tokens ausentes, inválidos, expirados ou associados a usuários inexistentes retornam 401. Os três endpoints estão documentados em `/docs`. No Swagger, faça o login e cole somente o valor de `access_token` no botão **Authorize** para testar a rota protegida.

Para executar a API pelo ambiente virtual, após o PostgreSQL estar saudável:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Acesse `http://127.0.0.1:8000/docs`. O arquivo `.env` é sempre lido da raiz do repositório, independentemente do diretório de execução.

O fuso de negócio é o de Teresina/Piauí, representado pelo identificador IANA `America/Fortaleza`. A aplicação, suas conexões e o serviço PostgreSQL do Compose usam esse fuso. `America/Teresina` não é um identificador válido.

## Execução completa pelo Docker Compose

Com o `.env` configurado e `JWT_SECRET_KEY` preenchida conforme a preparação acima, execute na raiz:

```powershell
docker compose up --build -d
docker compose ps
docker compose exec -T backend python -m alembic current
docker compose exec -T backend python -m alembic check
```

O backend aguarda o PostgreSQL saudável, aplica as migrations e inicia a API sem `--reload`, com usuário de sistema sem root. O health check do backend verifica a resposta HTTP da raiz; o banco possui seu próprio health check. A imagem não copia `.env`, ambiente virtual ou testes. A configuração é fornecida por variáveis de ambiente, e uma chave JWT vazia impede a inicialização da aplicação.

A API fica em `http://127.0.0.1:8000/docs` por padrão. Se a porta estiver ocupada, configure `API_PORT=8001` no `.env` e execute `docker compose up -d backend`; nesse caso, acesse `http://127.0.0.1:8001/docs`. O processo dentro do container continua usando a porta 8000. Use apenas uma API na mesma porta ao escolher entre a execução local e a execução pelo Compose.

A porta do PostgreSQL é `POSTGRES_PORT=55439` por padrão. No Windows, se ela estiver reservada ou ocupada, configure uma porta livre, por exemplo `POSTGRES_PORT=15432`, e atualize também a porta de `DATABASE_URL` para o acesso pelo host. Dentro do Compose, `DATABASE_HOST=db` e `DATABASE_PORT=5432` substituem apenas host e porta da URL; usuário, senha, banco e parâmetros são preservados, inclusive senhas com caracteres codificados. Essas substituições não precisam ser definidas no `.env` para a execução local.

As conexões da aplicação têm prazo padrão de cinco segundos (`DATABASE_CONNECT_TIMEOUT_SECONDS`) e espera por bloqueio de cinco segundos (`DATABASE_LOCK_TIMEOUT_MS=5000`). Os limites são configuráveis; falhas temporárias retornam 503 sem repetição automática. O Alembic usa o prazo de conexão, mas não impõe o prazo de bloqueio da aplicação às migrations. A inicialização automática das migrations é destinada a esta implantação com uma instância da API; implantações com réplicas devem coordenar migrations separadamente.

Para acompanhar a inicialização, use `docker compose logs backend`. Para interromper os serviços preservando o banco, use `docker compose stop`. Não use `down -v` se precisar preservar o volume. A revisão validada é `0003 (head)`; nenhuma migration nova foi criada nesta revisão de qualidade.

## Provisionamento de administradores

Com o banco configurado e as migrations aplicadas, execute em `backend/`:

```powershell
.\.venv\Scripts\python.exe -m app.cli create-admin --name "João Silva" --email "joao@example.com"
```

O comando solicita e confirma a senha sem exibi-la no terminal e armazena somente o hash Argon2id. Não informe a senha como argumento. Se o terminal não suportar entrada oculta, a operação é cancelada. O nome e o e-mail seguem a validação do cadastro, e a senha deve ter pelo menos oito caracteres. Escolha um e-mail ainda não cadastrado: o comando rejeita duplicatas e não promove nem altera contas existentes. Ele retorna código 0 no sucesso e 1 nas falhas tratadas. Use as credenciais criadas no endpoint normal de login. O cadastro público continua criando apenas usuários com papel `user`.

Com o backend no Docker, use `docker compose exec backend python -m app.cli create-admin --name "João Silva" --email "joao@example.com"`. Execute em um terminal interativo, pois a senha é solicitada com entrada oculta.

## Cadastro de salas

No Swagger (`/docs`), autentique-se com uma conta administrativa em `POST /auth/login` e cole o token em **Authorize**. No grupo **Salas**, execute `POST /rooms` com:

```json
{
  "name": "Sala de reunião",
  "number": "001",
  "capacity": 8,
  "location": "Primeiro andar"
}
```

O número é opcional e não precisa ser único. A sala é criada ativa; não envie `is_active` no cadastro. A API retorna 201 com os dados da sala, 401 para credenciais ausentes ou inválidas, 403 para usuários comuns e 422 para entradas inválidas. Os schemas de entrada e saída e as respostas estão documentados no Swagger.

## Listagem de salas

Execute `GET /rooms` com `Authorization: Bearer <token>` de um usuário ou administrador. A resposta 200 é uma lista de objetos com os campos de `RoomResponse`, incluindo salas ativas e inativas, ordenadas por ID crescente. Sem salas cadastradas, retorna `[]`. Credenciais ausentes ou inválidas retornam 401. Esta listagem não possui filtros ou paginação e não calcula disponibilidade de horários.

## Edição de salas

Administradores podem executar `PUT /rooms/{room_id}` com token Bearer e o mesmo corpo do cadastro: `name`, `capacity` e `location` obrigatórios, além de `number` opcional. Os dados descritivos são substituídos; omitir `number` ou enviar `null` remove o número anterior. O status ativo/inativo é preservado, e `is_active` é rejeitado no corpo. A operação retorna 200 com `RoomResponse`, 401 para credenciais inválidas, 403 para usuários comuns, 404 para sala inexistente e 422 para entrada inválida. O ID deve ser inteiro positivo dentro do limite INTEGER do PostgreSQL. Não é uma atualização parcial; envie todos os campos obrigatórios.

## Desativação de salas

Administradores podem executar `PATCH /rooms/{room_id}/deactivate` com token Bearer, sem corpo de requisição. Retorna 200 com a sala e `is_active: false`, preservando os demais dados e todas as reservas existentes, inclusive seus status. Repetir a operação retorna a sala inativa com 200. A sala continua aparecendo na listagem. Credenciais inválidas retornam 401, usuários comuns recebem 403, sala inexistente retorna 404 e ID inválido retorna 422. Não há operação de reativação. A regra R7 é garantida pelos serviços de criação de reservas e desativação, que coordenam o acesso à sala por bloqueio transacional.

## Criação de reservas

Após aplicar as migrations, execute `POST /reservations` com token Bearer de usuário ou administrador:

```json
{
  "room_id": 1,
  "start_at": "2030-01-02T09:00:00-03:00",
  "end_at": "2030-01-02T10:00:00-03:00"
}
```

Substitua a sala e as datas por valores disponíveis e futuros. O responsável é o usuário autenticado; não envie `user_id` ou `status`. Datas exigem formato ISO 8601 com offset ou `Z`; a resposta 201 usa UTC e status `active`. A reserva deve durar entre 30 minutos e 4 horas e ocorrer no mesmo dia entre 07:00 e 20:00, no fuso de Teresina (`America/Fortaleza`). Não são permitidos início no passado, sala inativa, sobreposição de reservas ativas ou mais de três reservas ativas futuras por usuário. Reservas adjacentes são permitidas. Administradores seguem as mesmas regras de criação.

A API retorna 401 para credenciais inválidas, 404 para sala inexistente, 409 para sobreposição, sala inativa ou limite atingido, 422 para dados/período inválidos e 503 para falha temporária de bloqueio/transação. Não há repetição automática. Os contratos estão no Swagger (`/docs`).

A migration `0003` instala `btree_gist` em `public`, cria a exclusion constraint contra sobreposição e um índice parcial por usuário/início. Execute `python -m alembic upgrade head` em `backend/`, com o ambiente virtual e a conexão configurados. A role precisa de permissão para instalar a extensão; dados ativos já sobrepostos impedem a migration, sem exclusão automática. Uma extensão preexistente em outro schema exige alinhamento antes do upgrade. O downgrade preserva a extensão compartilhada.

O serviço usa READ COMMITTED e bloqueia usuário e sala nessa ordem até o commit/rollback. A desativação também bloqueia e relê a sala. O relógio é consultado após a espera por bloqueios. R1 possui garantia na constraint do banco; R5 e R7 dependem do protocolo seguido pelos serviços. Detalhes e trade-offs estão na ADR-016 de [docs/decisions.md](docs/decisions.md).

## Listagem de reservas

Execute `GET /reservations` com token Bearer. Usuários comuns veem somente as próprias reservas; administradores veem todas. A consulta inclui reservas ativas, canceladas e passadas, ordenadas por `start_at` e, em caso de empate, `id`, ambos crescentes. Os campos dos itens seguem `ReservationResponse`, com datas em UTC.

Os parâmetros `page` (padrão 1) e `page_size` (padrão 20, entre 1 e 100) controlam a paginação. A resposta 200 contém `items`, `total`, `page` e `page_size`. O total considera somente as reservas visíveis que atendem aos filtros. Uma página sem resultados retorna `items: []`, mantendo o total; não retorna 404.

Administradores podem combinar `room_id`, `user_id`, `date_from` e `date_to`. As datas usam `AAAA-MM-DD` e incluem os dias inicial e final inteiros no fuso `America/Fortaleza`. Retornam reservas com algum trecho no período, incluindo as que começaram antes dele. Os limites podem ser usados separadamente. Por exemplo: `GET /reservations?room_id=1&date_from=2030-01-02&date_to=2030-01-03&page=1&page_size=20`. IDs sem correspondência retornam página vazia. A data final deve ser igual ou posterior à inicial e anterior a 31/12/9999.

Filtros enviados por usuários comuns retornam 403; eles podem usar apenas paginação. Credenciais inválidas retornam 401 e parâmetros inválidos ou desconhecidos retornam 422. O papel é consultado no banco a cada requisição. A contagem e a busca dos itens são consultas separadas sob READ COMMITTED; alterações concorrentes podem fazer o total refletir um instante ligeiramente anterior à página. Nenhuma migration adicional é necessária para esta listagem.

Mensagens de validação de data/hora na criação são retornadas em português no campo `detail[].msg`, com exemplo de preenchimento. Datas inválidas e ausência de fuso recebem mensagens específicas; a API não exige que uma futura interface mostre o texto bruto.

## Cancelamento de reservas

Execute `PATCH /reservations/{reservation_id}/cancel` com token Bearer, sem corpo. Usuários comuns cancelam apenas as próprias reservas; administradores podem cancelar qualquer uma. Ambos precisam respeitar pelo menos uma hora de antecedência, inclusive exatamente uma hora. O relógio do banco é consultado depois da espera pelos bloqueios.

A resposta 200 contém os dados da reserva, `status: "cancelled"`, `cancelled_at` em UTC e `cancelled_by` com o ID do solicitante. O registro é preservado. Uma repetição autorizada retorna o cancelamento original sem substituir responsável ou horário, inclusive após o início da reserva. Uma sala inativa não impede o cancelamento. O histórico continua na listagem; a reserva cancelada deixa de consumir a cota de futuras e de bloquear o intervalo na sala.

Credenciais inválidas retornam 401; falta de permissão, 403; reserva inexistente, 404; antecedência insuficiente ou alteração inesperada da sala durante a operação, 409; ID inválido, 422; falha temporária da transação, 503. Os bloqueios seguem a ordem solicitante → sala → reserva, com releitura do papel e do registro e gravação conjunta do status e da auditoria. Não há nova migration para esta operação; os campos já existem no schema. Detalhes na ADR-018 de [docs/decisions.md](docs/decisions.md).

## Disponibilidade de salas

Execute `GET /rooms/{room_id}/availability?date=2030-01-02` com token Bearer de usuário ou administrador. A data usa `AAAA-MM-DD` e representa o dia no fuso `America/Fortaleza`. A resposta 200 contém `room_id`, `date`, `timezone`, `is_active` e `free_intervals`, com início/término em UTC. Por exemplo, um dia sem reservas possui um intervalo das 07h às 20h locais, equivalente a `10:00:00Z` até `23:00:00Z` nessa data.

Apenas reservas ativas da sala bloqueiam os horários; canceladas são ignoradas. Salas inativas retornam `is_active: false` e lista vazia; salas ativas totalmente ocupadas retornam `is_active: true` e lista vazia. O resultado não expõe responsáveis nem dados das reservas. Credenciais inválidas retornam 401, sala inexistente retorna 404 e ID/data/parâmetros inválidos retornam 422. Datas inválidas recebem orientação em português com exemplo de preenchimento.

A consulta mostra o dia inteiro, inclusive para datas passadas, e preserva todas as lacunas, mesmo menores que 30 minutos ou maiores que 4 horas. Os limites de uma reserva são verificados no cadastro, não usados para ocultar intervalos livres. A resposta é uma leitura informativa em um único snapshot de status e ocupação; não bloqueia horários nem garante que continuem livres na criação. A operação não requer nova migration ou dependência. Detalhes na ADR-019 de [docs/decisions.md](docs/decisions.md).

## Respostas de erro e limites

Erros HTTP de negócio usam `{"detail": "mensagem"}`. Erros de validação retornam 422 com `detail` como lista de objetos contendo somente `loc`, `msg` e `type`. As mensagens são em português; valores recebidos e contexto interno (`input`/`ctx`) não são devolvidos, evitando ecoar senhas, tokens e o corpo da requisição. Os cabeçalhos `WWW-Authenticate` e `Allow` são preservados. Erros inesperados retornam 500 genérico; falhas operacionais do banco retornam 503 genérico, sem SQL, parâmetros ou detalhes do driver no corpo.

Tokens exigem assinatura HS256, validade temporal e identificador textual canônico no intervalo INTEGER positivo do banco. Senhas usam Argon2id. O cadastro público rejeita papel administrativo. A URL do banco e a chave JWT são omitidas da representação/serialização normal das configurações; isso não substitui proteger o `.env` e o acesso administrativo ao Docker. As credenciais de exemplo são exclusivas de desenvolvimento local.

A disponibilidade é informativa; a criação faz a validação definitiva. A paginação usa duas consultas sob READ COMMITTED e pode refletir instantes diferentes diante de escritas simultâneas. Os serviços de escrita confirmam a transação da sessão e não devem receber escritas pendentes não relacionadas; uma falha de leitura após o commit não desfaz a gravação. R1 tem garantia adicional no banco; R5 e R7 dependem de escritores que respeitem o protocolo dos serviços. Não há refresh tokens, revogação individual, reativação de salas ou repetição automática de operações. Os detalhes e alternativas estão nas ADRs de [docs/decisions.md](docs/decisions.md).

## Testes

Em `backend/`, configure uma URL PostgreSQL para os testes:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://room_booking:room_booking@127.0.0.1:55439/room_booking"
.\.venv\Scripts\python.exe -m pytest
```

Os testes de integração criam e removem apenas schemas temporários com nomes aleatórios. O usuário de testes precisa de permissão para criar schemas. Sem `TEST_DATABASE_URL`, esses testes são ignorados; isso não equivale à validação da integração.

Cache e arquivos temporários do Pytest ficam centralizados em `backend/.pytest/`: `cache/` para o cache ativo, `tmp/` para as fixtures temporárias e `previous/` para os diretórios antigos preservados durante a organização. A configuração usa a raiz do backend mesmo ao executar os testes pela raiz do monorepo. O Pytest limpa `tmp/` entre execuções; não guarde arquivos do projeto ali. A pasta inteira é ignorada pelo Git. Use a configuração padrão; um `--basetemp` explícito continua permitindo escolher outro local.

Use a mesma porta, banco e credenciais configurados para seu ambiente. A extensão compartilhada `btree_gist` permanece em `public` após os testes e não é removida pelo downgrade. O arquivo `.env` não é versionado. A revisão final executou 380 testes com PostgreSQL, `pip check`, build limpo da imagem, `alembic current/check` e um fluxo HTTP real com dados temporários removidos ao final.

A suíte cobre autenticação, gerenciamento de salas, criação/listagem/cancelamento de reservas, disponibilidade, migrations, compatibilidade com a variante local da revisão `0001`, defaults, fuso, duração e consistência do cancelamento. Os testes de concorrência usam conexões independentes, eventos e observação dos bloqueios PostgreSQL: sobreposição, limite de três futuras, criação versus desativação, canceladores simultâneos, cancelamento versus criação e revalidação do relógio após espera. R6 inclui testes do limite exato de uma hora e de rollback sem auditoria parcial. Disponibilidade inclui testes de intervalos, calendário, salas inativas, privacidade e consistência de snapshot durante uma alteração concorrente.

## Uso de inteligência artificial

ChatGPT auxiliou na discussão da modelagem, revisão de atributos, constraints e alternativas de concorrência, conforme relato da desenvolvedora. Codex auxiliou na revisão do repositório, elaboração e organização da documentação, correções do schema e configuração e testes de integração. Os detalhes e limites de validação estão em [docs/ai-usage.md](docs/ai-usage.md).
