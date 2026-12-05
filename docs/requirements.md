# Requisitos do Sistema — Sala Livre

## 1. Contexto

O Sala Livre é um sistema de gerenciamento de reservas de salas de reunião.

Atualmente, as reservas são realizadas por meio de uma planilha compartilhada, o que permite conflitos de horários e reservas simultâneas para uma mesma sala.

O objetivo do sistema é centralizar o gerenciamento das reservas por meio de uma API REST confiável, garantindo a integridade dos dados e o cumprimento das regras de negócio.

## 2. Requisitos funcionais

### 2.1. Autenticação e usuários

- RF01 — Permitir o cadastro de usuários.
- RF02 — Permitir a autenticação de usuários por meio de token.
- RF03 — Disponibilizar dois papéis de acesso: `user` e `admin`.
- RF04 — Armazenar senhas utilizando algoritmos seguros de hash.

### 2.2. Gerenciamento de salas

- RF05 — Permitir que administradores cadastrem salas.
- RF06 — Permitir que administradores editem salas.
- RF07 — Permitir a listagem de salas por usuários e administradores.
- RF08 — Permitir que administradores desativem salas.
- RF09 — Armazenar, no mínimo, nome, capacidade, localização e status de cada sala.
- RF10 — Preservar as reservas existentes quando uma sala for desativada.

### 2.3. Gerenciamento de reservas

- RF11 — Permitir que usuários autenticados criem reservas informando sala, horário de início e horário de término.
- RF12 — Permitir que usuários consultem suas próprias reservas.
- RF13 — Permitir que administradores consultem todas as reservas.
- RF14 — Disponibilizar filtros administrativos por sala, usuário e intervalo de datas.
- RF15 — Disponibilizar paginação nas listagens de reservas.
- RF16 — Permitir que usuários cancelem exclusivamente suas próprias reservas.
- RF17 — Permitir que administradores cancelem qualquer reserva, respeitando as regras de negócio.
- RF18 — Preservar o registro de reservas canceladas, alterando seu status em vez de excluí-las.

### 2.4. Disponibilidade

- RF19 — Disponibilizar um endpoint para consulta de disponibilidade por sala e data.
- RF20 — Retornar os intervalos livres do dia, considerando as reservas ativas.

## 3. Regras de negócio

| ID | Descrição |
|---|---|
| R1 | Duas reservas ativas não podem se sobrepor na mesma sala. |
| R2 | Não é permitido realizar reservas em horários passados. |
| R3 | Uma reserva deve possuir duração mínima de 30 minutos e máxima de 4 horas. |
| R4 | As reservas devem iniciar e terminar entre 07:00 e 20:00, dentro do mesmo dia. |
| R5 | Um usuário pode possuir, simultaneamente, no máximo três reservas ativas futuras. |
| R6 | Uma reserva somente pode ser cancelada com antecedência mínima de uma hora em relação ao seu início. |
| R7 | Não é permitido realizar novas reservas em salas inativas. |

### 3.1. Controle de concorrência

A regra R1 deve ser garantida mesmo diante de requisições simultâneas.

A simples consulta de disponibilidade antes da inserção de uma reserva não constitui uma estratégia suficiente para garantir a integridade dos dados.

A solução adotada deverá ser documentada e validada por testes automatizados.

### 3.2. Estados das salas e reservas

O status administrativo de uma sala não deve ser confundido com sua disponibilidade.

Uma sala ativa pode estar livre ou ocupada em determinado intervalo.

Uma sala inativa não aceita novas reservas, mas suas reservas anteriores permanecem válidas.

O cancelamento de uma reserva não implica sua exclusão física do banco de dados.

## 4. Requisitos não funcionais e técnicos

- RNF01 — Utilizar Python ou Node.js no backend.
- RNF02 — Utilizar um banco de dados relacional.
- RNF03 — Garantir a segurança das credenciais dos usuários.
- RNF04 — Validar os dados de entrada em todos os endpoints.
- RNF05 — Padronizar as respostas de erro.
- RNF06 — Utilizar códigos de status HTTP adequados.
- RNF07 — Versionar alterações na estrutura do banco por meio de migrations.
- RNF08 — Implementar testes automatizados para todas as regras R1 a R7.
- RNF09 — Disponibilizar um ambiente de execução reproduzível.
- RNF10 — Documentar os endpoints da API.
- RNF11 — Manter um histórico incremental e real de commits.
- RNF12 — Garantir o controle de concorrência das reservas.

## 5. Funcionalidades opcionais

Em ordem de prioridade estabelecida pelo desafio:

1. Seed com dados de exemplo.
2. Logs estruturados e endpoint de health check.
3. Rate limiting no login.
4. Cache de disponibilidade com invalidação adequada.
5. Pipeline de integração contínua com lint e testes.
6. Deploy em ambiente público.
7. Frontend mínimo para utilização do sistema.

As funcionalidades opcionais somente deverão ser priorizadas após a consolidação dos requisitos obrigatórios.

## 6. Critérios de avaliação

| Critério | Peso |
|---|---:|
| Corretude das regras de negócio | 25% |
| Modelagem de dados e tratamento de concorrência | 20% |
| Qualidade de código e separação de responsabilidades | 20% |
| Testes automatizados | 15% |
| Design da API e tratamento de erros | 10% |
| Documentação e experiência de execução | 10% |

## 7. Entregáveis

- Repositório Git com histórico incremental de desenvolvimento.
- Documentação dos endpoints.
- Migrations versionadas.
- Testes automatizados.
- README contendo instruções de execução, decisões arquiteturais, estratégia de concorrência, limitações e trade-offs.
- Registro das contribuições relevantes de ferramentas de inteligência artificial.

## 8. Gerenciamento de requisitos

Os requisitos deste documento foram organizados a partir do desafio técnico fornecido pela GreenWave.

A numeração dos requisitos funcionais e não funcionais foi criada para facilitar sua rastreabilidade.

Requisitos ambíguos deverão ser analisados e as decisões adotadas deverão ser registradas em `docs/decisions.md`.

Nenhuma alteração de escopo deverá ser realizada sem aprovação prévia.