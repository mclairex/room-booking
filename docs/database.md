# Modelagem de Dados — Sala Livre

## 1. Objetivo e status

Este documento descreve a modelagem aprovada para o Sala Livre e as estratégias propostas para garantir integridade e concorrência.

O sistema possuirá três tabelas principais:

- `users`: usuários, credenciais e papéis de acesso.
- `rooms`: salas de reunião e seus estados administrativos.
- `reservations`: reservas e informações de cancelamento.

A revisão `0002` alinha os atributos dos modelos e do banco com a modelagem aprovada. As CHECK constraints de domínio, capacidade, ordem dos horários, duração e consistência do cancelamento estão implementadas. A revisão `0003` adiciona a exclusion constraint de reservas ativas e um índice parcial por usuário/início. Criação, desativação e cancelamento implementam bloqueios transacionais, com testes PostgreSQL. R1 a R7 estão implementadas e testadas. A disponibilidade é calculada a partir de reservas ativas, sem nova persistência ou migration. A implementação das migrations não implica sua aplicação automática ao banco de uso da aplicação.

### Classificação das definições

- **Modelagem aprovada:** atributos, tipos, relacionamentos e comportamentos apresentados pela desenvolvedora como aprovados.
- **Estratégia proposta:** abordagem técnica que depende de validação antes da implementação.
- **Pendente:** detalhe que ainda exige definição.

As justificativas, alternativas e trade-offs das decisões relevantes deverão ser registrados em [decisions.md](decisions.md).

## 2. Tecnologias de persistência

A persistência utilizará a stack prevista na arquitetura:

- PostgreSQL como banco de dados relacional.
- SQLAlchemy para mapeamento objeto-relacional.
- Alembic para versionamento das alterações do banco.

As alterações no schema deverão ser realizadas por migrations versionadas.

Uma migration já aplicada não deverá ser alterada como forma de atualizar bancos existentes. Correções deverão ser registradas em novas migrations, salvo uma reorganização inicial explicitamente acordada para ambientes descartáveis.

## 3. Diagrama entidade-relacionamento

```mermaid
erDiagram
    users ||--o{ reservations : realiza
    rooms ||--o{ reservations : recebe
    users o|--o{ reservations : cancela

    users {
        integer id PK
        varchar name
        varchar email UK
        text password_hash
        varchar role
        timestamptz created_at
    }

    rooms {
        integer id PK
        varchar number
        varchar name
        integer capacity
        varchar location
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    reservations {
        integer id PK
        integer user_id FK
        integer room_id FK
        timestamptz start_at
        timestamptz end_at
        varchar status
        timestamptz cancelled_at
        integer cancelled_by FK
        timestamptz created_at
    }
```

O diagrama corresponde aos models SQLAlchemy e ao schema resultante da revisão `0003` (head). Os detalhes de tamanho, obrigatoriedade e valores padrão estão no dicionário de dados.

Restrições que a sintaxe `erDiagram` não representa (detalhes na seção 6):

- `ex_reservations_no_overlap`: exclusion constraint GiST que impede duas reservas `active` da mesma sala com intervalos `[start_at, end_at)` sobrepostos (R1). Requer a extensão `btree_gist`.
- `ck_reservations_end_after_start` e `ck_reservations_duration`: fim posterior ao início e duração entre 30 minutos e 4 horas (R3).
- `ck_reservations_status` e `ck_users_role`: domínios `active`/`cancelled` e `user`/`admin`.
- `ck_reservations_cancellation`: `cancelled_at` e `cancelled_by` são nulos em reservas ativas e obrigatórios em canceladas.
- `ck_rooms_capacity_positive`: capacidade maior que zero.
- Índices: `ix_reservations_room_period` (`room_id`, `start_at`, `end_at`) e `ix_reservations_user_future` (`user_id`, `start_at`, parcial em `status = 'active'`).
- As chaves estrangeiras não usam `ON DELETE CASCADE`; a API não exclui usuários, salas nem reservas.

## 4. Dicionário de dados

### 4.1. users

Armazena os usuários, os hashes das senhas e os papéis de acesso.

| Coluna | Tipo | Permite NULL? | Valor padrão | Restrições e finalidade |
|---|---|---|---|---|
| `id` | INTEGER | Não | Identidade automática | Chave primária |
| `name` | VARCHAR(150) | Não | — | Nome do usuário |
| `email` | VARCHAR(254) | Não | — | E-mail único, normalizado antes da persistência |
| `password_hash` | TEXT | Não | — | Hash da senha utilizando Argon2id |
| `role` | VARCHAR(20) | Não | `'user'` | Valores permitidos: `'user'` e `'admin'` |
| `created_at` | TIMESTAMPTZ | Não | `now()` | Instante de criação |

#### Comportamentos aprovados

- Senhas nunca serão armazenadas em texto puro.
- O hash não deverá ser exposto nas respostas da API.
- O cadastro público não poderá atribuir privilégios administrativos.
- O e-mail será normalizado antes da persistência.
- A unicidade será garantida pelo banco, inclusive diante de cadastros simultâneos.

#### Pendências

- Definir a política exata de normalização do e-mail e utilizá-la de forma consistente no cadastro e no login.
- Provisionamento de administradores por comando local `python -m app.cli create-admin`, conforme ADR-011. O comando cria uma conta nova e rejeita e-mails existentes sem promover usuários.

### 4.2. rooms

Armazena as salas e seus estados administrativos.

| Coluna | Tipo | Permite NULL? | Valor padrão | Restrições e finalidade |
|---|---|---|---|---|
| `id` | INTEGER | Não | Identidade automática | Chave primária |
| `number` | VARCHAR(20) | Sim | — | Identificador opcional da sala |
| `name` | VARCHAR(150) | Não | — | Nome da sala |
| `capacity` | INTEGER | Não | — | Deve ser maior que zero |
| `location` | VARCHAR(255) | Não | — | Localização da sala |
| `is_active` | BOOLEAN | Não | `TRUE` | Estado administrativo |
| `created_at` | TIMESTAMPTZ | Não | `now()` | Instante de criação |
| `updated_at` | TIMESTAMPTZ | Não | `now()` | Instante da última atualização |

#### Comportamentos aprovados

- `number` aceita identificadores alfanuméricos e preserva zeros à esquerda.
- Não foi aprovada uma restrição de unicidade para `number`.
- Salas serão desativadas em vez de excluídas.
- A desativação não cancelará nem excluirá reservas existentes.
- A aplicação será responsável por atualizar `updated_at`.

O campo `is_active` não representa disponibilidade temporal. Uma sala ativa pode estar ocupada em determinado intervalo; a disponibilidade será calculada a partir das reservas.

### 4.3. reservations

Armazena as reservas e os dados de cancelamento.

| Coluna | Tipo | Permite NULL? | Valor padrão | Restrições e finalidade |
|---|---|---|---|---|
| `id` | INTEGER | Não | Identidade automática | Chave primária |
| `user_id` | INTEGER | Não | — | Chave estrangeira para `users.id`; proprietário da reserva |
| `room_id` | INTEGER | Não | — | Chave estrangeira para `rooms.id` |
| `start_at` | TIMESTAMPTZ | Não | — | Instante de início |
| `end_at` | TIMESTAMPTZ | Não | — | Instante de término |
| `status` | VARCHAR(20) | Não | `'active'` | Valores permitidos: `'active'` e `'cancelled'` |
| `cancelled_at` | TIMESTAMPTZ | Sim | — | Instante do cancelamento |
| `cancelled_by` | INTEGER | Sim | — | Chave estrangeira para `users.id`; responsável pelo cancelamento |
| `created_at` | TIMESTAMPTZ | Não | `now()` | Instante de criação |

#### Comportamentos aprovados

- Reservas serão canceladas por alteração de status, sem exclusão física.
- Reservas não canceladas terão `cancelled_at` e `cancelled_by` nulos.
- Reservas canceladas terão ambos os campos preenchidos.
- O responsável pelo cancelamento poderá ser o proprietário ou um administrador autorizado.
- Não será criado um status persistido adicional para reservas encerradas.

Uma reserva com status `active` pode estar no futuro, em andamento ou encerrada. Sua situação temporal será derivada de `start_at` e `end_at`.

## 5. Relacionamentos e integridade referencial

### Usuário proprietário e reservas

- Um usuário pode possuir zero ou várias reservas.
- Cada reserva pertence obrigatoriamente a um usuário.

### Sala e reservas

- Uma sala pode possuir zero ou várias reservas.
- Cada reserva pertence obrigatoriamente a uma sala.

### Responsável pelo cancelamento e reservas

- Um usuário pode ser responsável pelo cancelamento de zero ou várias reservas.
- Uma reserva possui zero ou um responsável pelo cancelamento.
- Esse responsável é obrigatório quando o status é `cancelled`.

`user_id` e `cancelled_by` referenciam a mesma tabela, mas representam responsabilidades diferentes.

As chaves estrangeiras deverão impedir referências inexistentes. Não serão utilizadas exclusões em cascata que removam reservas ou comprometam seu histórico.

A escolha explícita entre `NO ACTION` e `RESTRICT` deverá ser validada antes da implementação. Não está sendo definida uma funcionalidade de exclusão de usuários.

## 6. Restrições de integridade

As expressões SQL desta seção documentam a definição pretendida; não representam migrations já executadas.

### 6.1. Identificadores

A estratégia implementada para as chaves primárias é:

```sql
id INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY
```

O uso de identidade automática evita que a aplicação precise calcular o próximo identificador.

### 6.2. Papéis de acesso

```sql
CHECK (role IN ('user', 'admin'))
```

Os papéis serão armazenados diretamente em `users`, sem tabelas adicionais de permissões.

O valor padrão `user` não substitui a proteção no cadastro público: a aplicação deverá impedir a atribuição de privilégios administrativos.

### 6.3. Capacidade da sala

```sql
CHECK (capacity > 0)
```

### 6.4. Status das reservas

```sql
CHECK (status IN ('active', 'cancelled'))
```

### 6.5. Ordem e duração dos horários

As CHECK constraints implementadas são:

```sql
CHECK (end_at > start_at)
```

```sql
CHECK (
    end_at - start_at >= INTERVAL '30 minutes'
    AND end_at - start_at <= INTERVAL '4 hours'
)
```

A primeira torna explícita a ordem dos horários. A segunda expressa os limites de duração da regra R3.

A aplicação também deverá validar esses valores para retornar mensagens adequadas ao cliente.

### 6.6. Consistência do cancelamento

```sql
CHECK (
    (
        status = 'active'
        AND cancelled_at IS NULL
        AND cancelled_by IS NULL
    )
    OR
    (
        status = 'cancelled'
        AND cancelled_at IS NOT NULL
        AND cancelled_by IS NOT NULL
    )
)
```

Essa constraint impede estados incompletos de cancelamento.

Ela não valida quem possui permissão para cancelar nem a antecedência mínima. Essas responsabilidades pertencem à aplicação.

### 6.7. Prevenção de sobreposição

A estratégia implementada para R1 na revisão `0003` utiliza a extensão `btree_gist` e a exclusion constraint `ex_reservations_no_overlap`:

```sql
EXCLUDE USING gist (
    room_id WITH =,
    tstzrange(start_at, end_at, '[)') WITH &&
)
WHERE (status = 'active')
```

A definição impede intervalos sobrepostos para a mesma sala entre reservas não canceladas.

A migration instala `btree_gist` em `public` quando ausente e usa explicitamente `public.gist_int4_ops`, permitindo schemas isolados no Alembic. Uma extensão preexistente em outro schema exige alinhamento administrativo antes da aplicação. A role precisa de permissão para instalar a extensão. O downgrade remove apenas a constraint e o índice parcial, preservando a extensão compartilhada. Dados ativos já sobrepostos impedem o upgrade sem serem excluídos ou corrigidos automaticamente.

## 7. Datas e fusos horários

### 7.1. Representação dos instantes

Os campos temporais utilizarão `TIMESTAMPTZ`.

Esse tipo representa um instante temporal; ele não preserva o nome do fuso originalmente informado.

A aplicação trabalha com objetos de data e hora com fuso. Na criação de reservas, a API exige strings ISO 8601 com offset ou `Z`, normaliza os instantes e serializa a resposta em UTC. Datas sem fuso e timestamps numéricos são rejeitados.

### 7.2. Fuso das regras de negócio

O fuso aprovado é o de Teresina/Piauí, representado pelo identificador IANA `America/Fortaleza`, para interpretar:

- O horário de funcionamento entre 07:00 e 20:00.
- A exigência de início e término no mesmo dia.
- A data utilizada na consulta de disponibilidade.

Essa escolha foi aprovada pela desenvolvedora. `America/Teresina` não existe na base IANA; a zona `America/Fortaleza` abrange o Piauí, conforme a [tabela oficial da tzdb](https://github.com/eggert/tz/blob/main/zone1970.tab). As conexões da aplicação e do Alembic e o serviço PostgreSQL do Compose utilizam essa zona. As futuras validações de horário deverão utilizar `settings.business_timezone`.

### 7.3. Intervalos temporais

A estratégia implementada utiliza intervalos com início inclusivo e fim exclusivo: `[)`.

Exemplo:

- Reserva A: 09:00 até 10:00.
- Reserva B: 10:00 até 11:00.

Essas reservas não se sobrepõem.

### 7.4. Atualização de timestamps

- `created_at` terá valor inicial definido pelo banco.
- `rooms.updated_at` será atualizado pela aplicação.
- Na criação de reservas, a referência temporal é obtida com `clock_timestamp()` após os bloqueios, evitando o instante fixo de início de transação de `now()`.

## 8. Estratégia inicial de indexação

A indexação deverá ser orientada pelas consultas previstas e validada conforme o uso real.

| Estrutura | Finalidade | Situação |
|---|---|---|
| Índices das chaves primárias | Busca e identificação dos registros | Criados pelas PKs |
| Índice único de `users.email` | Garantir unicidade e apoiar o login | Criado pela constraint UNIQUE |
| Índice GiST da exclusion constraint | Garantir R1 e apoiar operações com intervalos | Implementado na revisão 0003 |
| Índice parcial em `reservations(user_id, start_at)` para `status = 'active'` | Apoiar a contagem de reservas futuras não canceladas | Implementado na revisão 0003 |
| Índice em `reservations(user_id, start_at)` | Apoiar a listagem das reservas do usuário | Avaliar necessidade junto ao índice parcial |
| Índice B-tree por sala e início | Apoiar listagens e filtros por sala e período | Avaliar necessidade considerando o GiST |

Não deverão ser criados índices duplicando aqueles já produzidos por PKs, UNIQUEs ou exclusion constraints.

Não está previsto inicialmente um índice para `cancelled_by`, pois não há consulta obrigatória por responsável pelo cancelamento.

A composição final dos índices dependerá das consultas implementadas e da análise dos planos de execução.

## 9. Mapeamento das regras de negócio

| Regra | Responsabilidade da aplicação | Garantia ou estratégia no banco |
|---|---|---|
| R1 — Não sobrepor reservas ativas na mesma sala | Tratar violação específica como 409 | Exclusion constraint implementada e testada com escritas concorrentes |
| R2 — Não reservar no passado | Comparar o início com a referência temporal da operação | Sem CHECK dependente da passagem do tempo |
| R3 — Duração entre 30 minutos e 4 horas | Validação implementada no schema HTTP | CHECKs de ordem e duração implementadas; limites testados no PostgreSQL |
| R4 — Mesmo dia, entre 07:00 e 20:00 | Converter para o fuso de negócio e validar os limites | Sem constraint adicional definida nesta etapa |
| R5 — No máximo três reservas ativas futuras | Contar reservas com status `active` e início futuro | Bloqueio transacional do usuário implementado antes da contagem |
| R6 — Cancelamento com antecedência mínima de uma hora | Autorização e relógio após os bloqueios, com limite inclusivo de uma hora | Bloqueios solicitante → sala → reserva implementados e testados |
| R7 — Não reservar salas inativas | Reler e verificar o estado administrativo sob bloqueio | Bloqueio transacional da sala implementado em criação e desativação |

Constraints complementam as validações da aplicação. Nenhuma regra deverá ser considerada atendida apenas por estar descrita neste documento.

## 10. Estratégia de concorrência

As estratégias de criação, desativação e cancelamento desta seção estão implementadas e testadas com conexões PostgreSQL independentes, conforme as ADRs 016 e 018.

### 10.1. Sobreposição de reservas — R1

A consulta prévia de disponibilidade poderá melhorar a resposta ao usuário, mas não será a garantia definitiva.

Duas requisições podem consultar o mesmo intervalo antes que qualquer uma finalize a inserção. A exclusion constraint impede que ambas sejam confirmadas quando houver conflito, mesmo para inserções diretas fora do serviço.

A aplicação trata especificamente a violação de `ex_reservations_no_overlap`, executa rollback e retorna 409. Outros erros de integridade não são rotulados como conflito de horários.

### 10.2. Limite de reservas por usuário — R5

A criação de uma reserva executa:

1. Adquirir o bloqueio transacional do registro do usuário.
2. Consultar suas reservas não canceladas com início futuro.
3. Validar o limite de três.
4. Inserir a reserva dentro da mesma transação.
5. Liberar o bloqueio ao concluir ou reverter a transação.

O bloqueio deverá ocorrer antes da contagem. Todas as operações que possam aumentar essa contagem deverão respeitar o mesmo protocolo.

O isolamento READ COMMITTED permite que a contagem posterior à aquisição do bloqueio veja o commit da criação anterior. A contagem considera somente `active` com `start_at` posterior à referência temporal; reservas em andamento, passadas ou canceladas ficam de fora.

### 10.3. Desativação de salas — R7

A criação e a desativação usam `SELECT ... FOR UPDATE` da sala, com `populate_existing=True` para atualizar valores previamente carregados na sessão.

A criação verifica `is_active` após adquirir o bloqueio e o mantém até a conclusão da transação. Se a desativação confirmar primeiro, a criação é recusada; se a criação confirmar primeiro, sua reserva é preservada.

O objetivo é impedir que uma reserva seja criada com base em uma leitura desatualizada do estado da sala.

Reservas confirmadas antes da desativação permanecerão válidas.

### 10.4. Cancelamento — R6

O cancelamento executa:

1. Adquirir os bloqueios do solicitante, da sala e da reserva, nessa ordem.
2. Revalidar seu status e a autorização do solicitante.
3. Revalidar a antecedência mínima de uma hora com uma referência temporal atualizada.
4. Atualizar conjuntamente `status`, `cancelled_at` e `cancelled_by`.
5. Concluir a transação.

Uma repetição autorizada retorna o cancelamento original sem alterar responsável ou instante, inclusive se o prazo já tiver passado. A autorização é verificada antes dessa resposta. Cancelamentos em salas inativas são permitidos quando respeitam R6. O registro permanece armazenado e a auditoria é gravada junto ao status na mesma transação.

### 10.5. Ordem dos bloqueios

A criação bloqueia **usuário → sala**; a desativação bloqueia somente a sala; o cancelamento bloqueia **solicitante → sala → reserva**. Os serviços concluem a transação com commit ou rollback, reutilizando a transação iniciada pela autenticação. Nenhuma escrita não relacionada deve ser acumulada nessa sessão. O solicitante do cancelamento pode ser um administrador diferente do proprietário.

Todas as operações que adquirirem múltiplos bloqueios deverão seguir uma ordem consistente para reduzir o risco de deadlock.

Na criação, deadlocks, timeout de bloqueio, cancelamento de consulta e falha de serialização revertem a transação e geram 503 sem detalhes internos. Não há repetição automática. A aplicação configura prazo de conexão padrão de 5 segundos e lock_timeout padrão de 5000 ms, ajustáveis pelas variáveis documentadas na ADR-020; o Alembic usa somente o prazo de conexão. Os bloqueios serializam também solicitações não sobrepostas da mesma sala. R5 e R7 dependem de escritores que respeitem o protocolo; R1 possui garantia adicional na constraint do banco.

## 11. Segurança e preservação do histórico

- Credenciais de infraestrutura deverão ser fornecidas por variáveis de ambiente.
- Valores de exemplo não deverão ser tratados como credenciais de produção.
- Senhas serão armazenadas exclusivamente como hashes Argon2id.
- Hashes não deverão ser incluídos nos schemas de resposta.
- O backend deverá validar autenticação e autorização.
- O cadastro público não poderá criar administradores.
- Salas serão desativadas e reservas serão canceladas, preservando o histórico.
- Não serão utilizadas exclusões em cascata que removam reservas.

A modelagem não substitui as verificações de segurança da aplicação.

## 12. Evolução e estado da implementação

Em 06/12/2026, as divergências de atributos foram corrigidas na revisão `0002`: tamanhos de campos, hash como TEXT, número opcional e sem unicidade, papéis e status como VARCHAR com CHECK, IDs como identidade, nome `cancelled_by` e timestamps obrigatórios com fuso e expressão SQL `now()`.

A migration `0001` foi preservada conforme a versão já commitada. Os atributos adicionados durante sua edição local foram transferidos para `0002`, que aceita tanto o schema original quanto essa variante. A atualização preserva os registros e ajusta as sequências dos IDs. Dados incompatíveis com os novos limites e constraints causam falha transacional; não são truncados ou corrigidos silenciosamente. Timestamps nulos preexistentes também precisam ser corrigidos antes da atualização.

A revisão `0002` foi aplicada no banco local, que estava sem registros. `alembic check` não detectou diferenças entre banco e modelos. A suíte de integração verificou migrations em schemas isolados, reversão, preservação de registros da variante local, defaults, fuso, atualização de salas, limites de duração e consistência do cancelamento.

A reversão de `0002` restaura a estrutura original de `0001`, removendo `number`, `updated_at` e `cancelled_by`. Não deve ser executada para corrigir um banco com informações nesses campos sem avaliar a perda de dados. Campos que excedam os tamanhos antigos impedem a reversão em vez de serem truncados.

Desde a validação inicial de 0002, autenticação com Argon2id/JWT, gerenciamento de salas, criação/listagem/cancelamento de reservas e disponibilidade foram implementados. A revisão 0003 e os protocolos das ADRs 016 e 018 acrescentaram as garantias e os testes de R1, R5, R6 e R7. A consulta de disponibilidade da ADR-019 calcula os intervalos sem novas tabelas ou colunas. Os registros históricos de aplicação de migrations acima não significam aplicação automática das revisões posteriores ao banco de uso da aplicação.

## 13. Pendências de validação

A revisão final confirmou a revisão 0003 no schema de uso da API e `alembic check` sem diferenças. As três chaves estrangeiras de reservas usam NO ACTION, preservando histórico sem exclusão em cascata. Foram inspecionados os índices e caminhos de plano para contagem por usuário e consulta por sala, com seleção sequencial desabilitada somente na transação de diagnóstico; isso comprova caminhos disponíveis, não desempenho em produção sob carga.

- [x] Alinhar models, migrations e banco com os atributos aprovados.
- [x] Definir a normalização de e-mail (strip e lowercase nos schemas de cadastro/login).
- [x] Definir o provisionamento inicial de administradores por comando local (ADR-011).
- [x] Aprovar Teresina/Piauí como localidade de negócio e configurar `America/Fortaleza` como identificador IANA.
- [x] Definir o contrato temporal de criação, listagem e cancelamento da API.
- [x] Validar a criação da extensão `btree_gist`.
- [x] Revisar nomes das constraints existentes e ações referenciais NO ACTION.
- [x] Definir isolamento, ordem dos bloqueios e tratamento de falhas transacionais de criação/cancelamento.
- [x] Validar os índices e caminhos básicos de plano das consultas implementadas.
- [x] Testar migrations em schemas PostgreSQL isolados e verificar sua reversão.
- [x] Verificar a consistência entre o schema e o metadata do SQLAlchemy.
- [x] Implementar testes automatizados para R1 a R7.
- [x] Testar concorrência na criação de reservas, no limite por usuário e na desativação de salas.
- [x] Testar cancelamentos concorrentes e casos nos limites de horário.

A aprovação da modelagem não representa aprovação automática de detalhes técnicos ainda pendentes.

## 14. Referências internas

- [Requisitos do sistema](requirements.md)
- [Arquitetura de software](architecture.md)
- [Decisões técnicas](decisions.md)
- [Backlog de desenvolvimento](tasks.md)
- [Registro de utilização de IA](ai-usage.md)
