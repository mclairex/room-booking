# Sala Livre

Sistema de gerenciamento de reservas de salas de reunião, desenvolvido com foco na integridade dos dados, prevenção de conflitos de horários e controle de acesso.

## Tecnologias

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker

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

Projeto em desenvolvimento. A aplicação inicial, os modelos e as migrations do schema principal estão disponíveis. O cadastro com Argon2id, o login HTTP, as funções de geração e validação de JWT, a identificação do usuário em rotas protegidas, a dependência de autorização administrativa e o comando de provisionamento de administradores estão implementados. Cadastro, edição e desativação de salas estão disponíveis em `POST /rooms`, `PUT /rooms/{room_id}` e `PATCH /rooms/{room_id}/deactivate`, restritos a administradores, e a listagem em `GET /rooms`, para usuários e administradores autenticados. Os serviços de reservas e suas regras de concorrência permanecem pendentes.

## Execução local — Windows / PowerShell

Na raiz do repositório, com Python 3.12 e Docker Compose disponíveis:

```powershell
Copy-Item .env.example .env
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

Após o PostgreSQL estar saudável:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Acesse `http://127.0.0.1:8000/docs`. O arquivo `.env` é sempre lido da raiz do repositório, independentemente do diretório de execução.

O fuso de negócio é o de Teresina/Piauí, representado pelo identificador IANA `America/Fortaleza`. A aplicação, suas conexões e o serviço PostgreSQL do Compose usam esse fuso. `America/Teresina` não é um identificador válido.

## Provisionamento de administradores

Com o banco configurado e as migrations aplicadas, execute em `backend/`:

```powershell
.\.venv\Scripts\python.exe -m app.cli create-admin --name "João Silva" --email "joao@example.com"
```

O comando solicita e confirma a senha sem exibi-la no terminal e armazena somente o hash Argon2id. Não informe a senha como argumento. Se o terminal não suportar entrada oculta, a operação é cancelada. O nome e o e-mail seguem a validação do cadastro, e a senha deve ter pelo menos oito caracteres. Escolha um e-mail ainda não cadastrado: o comando rejeita duplicatas e não promove nem altera contas existentes. Ele retorna código 0 no sucesso e 1 nas falhas tratadas. Use as credenciais criadas no endpoint normal de login. O cadastro público continua criando apenas usuários com papel `user`.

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

Administradores podem executar `PATCH /rooms/{room_id}/deactivate` com token Bearer, sem corpo de requisição. Retorna 200 com a sala e `is_active: false`, preservando os demais dados e todas as reservas existentes, inclusive seus status. Repetir a operação retorna a sala inativa com 200. A sala continua aparecendo na listagem. Credenciais inválidas retornam 401, usuários comuns recebem 403, sala inexistente retorna 404 e ID inválido retorna 422. Não há operação de reativação. A regra R7, que impede novas reservas em salas inativas, ainda será implementada no serviço de reservas junto ao controle de concorrência.

## Testes

Em `backend/`, configure uma URL PostgreSQL para os testes:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://room_booking:room_booking@localhost:55439/room_booking"
.\.venv\Scripts\python.exe -m pytest
```

Os testes de integração criam e removem apenas schemas temporários com nomes aleatórios. O usuário de testes precisa de permissão para criar schemas. Sem `TEST_DATABASE_URL`, esses testes são ignorados; isso não equivale à validação da integração.

A suíte cobre migrations, compatibilidade com a variante local da revisão `0001`, defaults, fuso, atualização de salas, duração e consistência do cancelamento. As regras de concorrência R1, R5 e R7 e os demais serviços ainda precisam de implementação e testes.

## Uso de inteligência artificial

ChatGPT auxiliou na discussão da modelagem, revisão de atributos, constraints e alternativas de concorrência, conforme relato da desenvolvedora. Codex auxiliou na revisão do repositório, elaboração e organização da documentação, correções do schema e configuração e testes de integração. Os detalhes e limites de validação estão em [docs/ai-usage.md](docs/ai-usage.md).
