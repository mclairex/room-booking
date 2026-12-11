# Sala Livre

API REST para reserva de salas de reunião, com frontend em Next.js. Desenvolvido para o desafio técnico da GreenWave.

**Em produção:** [aplicação](https://room-booking-kappa-teal.vercel.app/) (Vercel) · [API](https://room-booking-pu36.onrender.com/) (Render) · [Swagger](https://room-booking-pu36.onrender.com/docs) · banco no Neon.

O backend usa plano gratuito e "dorme" após ~15 min sem uso. Se a aplicação responder 503, abra a [API](https://room-booking-pu36.onrender.com/), aguarde a resposta (pode levar cerca de 1 minuto) e tente de novo.

## Como rodar o projeto

Requisito: Docker com Docker Compose.

```bash
git clone https://github.com/mclairex/room-booking.git
cd room-booking
docker compose up --build
```

Sobe o PostgreSQL e a API e aplica as migrations. Não é preciso criar `.env`. Swagger em http://127.0.0.1:8000/docs.

Para criar um administrador (a senha é pedida no terminal):

```bash
docker compose exec backend python -m app.cli create-admin --name "Admin" --email "admin@example.com"
```

Frontend (opcional, requer Node.js 22.18+):

```bash
cd frontend
echo "API_BASE_URL=http://127.0.0.1:8000" > .env.local
npm ci
npm run dev
```

Acesse http://localhost:3000.

## Como rodar os testes

Com o banco do Compose em execução:

```bash
docker compose run --rm --no-deps -v ./backend:/app/backend \
  -e TEST_DATABASE_URL=postgresql+psycopg://room_booking:room_booking@db:5432/room_booking \
  backend python -m pytest -q -p no:cacheprovider --basetemp=/tmp/pytest
```

Os testes criam um schema temporário e o removem ao final. Última execução (11/12/2026): 402 testes aprovados. As regras R1 a R7 têm testes, incluindo testes de concorrência com conexões PostgreSQL simultâneas.

Frontend: `npm run test:unit`, dentro de `frontend/`.

## Decisões de arquitetura

- **FastAPI + Pydantic:** validação declarativa das entradas e Swagger gerado a partir do código.
- **PostgreSQL:** é o banco que oferece a exclusion constraint usada para resolver a R1.
- **Camadas simples:** `routers` (HTTP) → `services` (regras e transações) → `models` (SQLAlchemy), sem abstrações extras, adequado ao tamanho do projeto.
- **Alembic:** migrations versionadas, aplicadas automaticamente ao subir o container.
- **Autenticação:** senhas com Argon2id e JWT. O papel (`user`/`admin`) é lido do banco a cada requisição, então uma mudança de papel vale na hora.
- **Administradores por linha de comando:** não há rota pública para virar admin nem senha padrão no repositório.
- **Frontend como intermediário:** o token fica em cookie HttpOnly no Next.js, que chama a API pelo servidor. O JavaScript do navegador nunca vê o token.

Interpretações de pontos ambíguos: o horário de referência é o de Teresina (`America/Fortaleza`); começar às 07:00 e terminar às 20:00 em ponto é permitido; a R6 vale também para administradores; reservas em andamento não contam no limite da R5.

Detalhes e alternativas em [docs/decisions.md](docs/decisions.md).

## Concorrência da R1

Consultar se o horário está livre e depois gravar não funciona: duas requisições simultâneas podem consultar ao mesmo tempo, ver o horário livre e gravar as duas.

Por isso, a regra fica no próprio banco, em uma exclusion constraint criada na migration [0003](backend/alembic/versions/20261208_0003_reservation_concurrency.py):

```sql
ALTER TABLE reservations ADD CONSTRAINT ex_reservations_no_overlap
EXCLUDE USING gist (
    room_id public.gist_int4_ops WITH =,
    tstzrange(start_at, end_at, '[)') WITH &&
) WHERE (status = 'active');
```

Ela impede duas reservas ativas na mesma sala com horários que se cruzam. Reservas encostadas (09:00–10:00 e 10:00–11:00) são permitidas, e reservas canceladas são ignoradas.

Quando duas requisições chegam juntas, o PostgreSQL faz a segunda esperar a primeira terminar e, se a primeira for confirmada, recusa a segunda. A API devolve **409**. O código não consulta sobreposição antes de gravar: quem decide é sempre o banco.

Testes em [test_reservation_concurrency.py](backend/tests/test_reservation_concurrency.py) disparam gravações simultâneas, pelo serviço de reservas e direto no banco, e confirmam que só uma é aceita.

## O que ficou de fora

Todos os requisitos obrigatórios foram implementados. Dos bônus, foram feitos o frontend e o deploy público.

Com mais tempo, eu faria:

- seed com dados de exemplo;
- health check que verifica o banco e logs estruturados;
- limite de tentativas de login;
- cache da disponibilidade;
- CI rodando lint e testes;
- frontend dentro do Docker Compose.

## Trade-offs aceitos

- **R1 dependente do PostgreSQL:** a constraint não existe em outros bancos, mas garante a regra até para gravações fora da API.
- **R5 e R7 protegidas por bloqueios no serviço:** simples e testado, mas uma gravação direta no banco poderia ignorá-las.
- **Sem nova tentativa automática:** se o banco demorar para liberar um bloqueio, a API responde 503 e o cliente decide se tenta de novo.
- **JWT sem refresh nem revogação:** não há sessões para guardar, mas o token vale até expirar (30 minutos).
- **Fuso único:** todas as regras usam o horário de Teresina; salas em outros fusos exigiriam mudança.
- **Hospedagem gratuita:** o projeto fica público sem custo, ao preço de lentidão na primeira requisição.

## Uso de inteligência artificial

- **ChatGPT:** planejamento do projeto, interpretação dos requisitos, estudo de conceitos técnicos, discussão da modelagem de dados e das estratégias de concorrência, e orientação na hospedagem e no diagnóstico de problemas em produção.
- **Codex:** auxílio substancial na implementação do backend e dos testes automatizados, além da implementação inicial do frontend.
- **Claude Code:** refatoração da interface, funcionalidades complementares do frontend, configuração do Docker e revisão da documentação.

Detalhes em [docs/ai-usage.md](docs/ai-usage.md). A responsabilidade pelas decisões técnicas e pela entrega é da desenvolvedora.

## Documentação

[Requisitos](docs/requirements.md) · [Arquitetura](docs/architecture.md) · [Banco de dados](docs/database.md) · [Decisões](docs/decisions.md) · [Uso de IA](docs/ai-usage.md) · [Diagramas](docs/diagrams/) · [Frontend](frontend/README.md)
