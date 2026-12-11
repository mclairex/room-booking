# Uso de Inteligência Artificial — Sala Livre

Este documento resume onde ferramentas de IA auxiliaram de forma relevante no desenvolvimento. A versão anterior, com o registro detalhado de cada sessão, arquivos afetados e validações parciais, continua disponível no histórico do Git.

## Diretrizes adotadas

- Sugestões da IA devem ser analisadas antes de incorporadas; mudanças arquiteturais exigem aprovação prévia da desenvolvedora.
- Credenciais e segredos não devem ser compartilhados com as ferramentas.
- Resultados de testes só são registrados quando efetivamente executados.

## Ferramentas e principais contribuições

### ChatGPT

- Planejamento do projeto e interpretação dos requisitos do desafio.
- Sugestão da stack e organização do monorepo.
- Estudo de conceitos técnicos.
- Discussão da modelagem de dados (`users`, `rooms`, `reservations`), das constraints e das estratégias de concorrência.
- Primeira versão dos documentos de requisitos, arquitetura e decisões.
- Orientação durante a hospedagem e no diagnóstico de problemas de integração em produção.

### Codex

Backend, sempre com testes automatizados:

- Organização do Alembic, correções do schema (migration `0002`) e configuração do fuso de Teresina (`America/Fortaleza`).
- Gerenciamento de salas: listagem, edição e desativação.
- Criação de reservas com as regras R1–R5 e R7, incluindo a migration `0003` (exclusion constraint da R1), bloqueios `FOR UPDATE` e testes de concorrência com PostgreSQL (ADR-016).
- Listagem paginada com filtros administrativos (ADR-017), cancelamento com a regra R6 (ADR-018) e disponibilidade por sala e data (ADR-019).
- Revisão de segurança e execução: respostas de erro sem eco de dados, limites de conexão e bloqueio, e execução do backend pelo Docker Compose (ADR-020 e ADR-021).

Frontend e repositório:

- Primeira versão do frontend: login e cadastro com cookie HttpOnly (ADR-022), calendário com disponibilidade real (ADR-023) e fluxo de criação, listagem e cancelamento de reservas (ADR-024).
- Smoke test HTTP do frontend.

### Claude Code

- Refatoração do modal de nova reserva, com linha do tempo do dia e aviso de conflito (ADR-026).
- Redesign das telas e do modal de salas, menu de conta, barra lateral recolhível e painel de controle de usuários.
- Tour de primeiro acesso (ADR-028).
- Revisão de conformidade com o desafio e explicação da estratégia da R1 no README.
- `docker compose up` sem `.env`, com chave JWT gerada no volume.
- Revisão final da documentação: reestruturação do README, diagramas de arquitetura e de sequência e ADR-029.

## Validação

A suíte do backend foi executada com PostgreSQL ao longo do desenvolvimento. Na revisão final, em 11/12/2026, foram aprovados 402 testes; no frontend, `npm run test:unit` aprovou 11 testes. O `npm run lint` do frontend mantém 7 erros e 1 aviso preexistentes.

As alterações no frontend também foram verificadas por build de produção, smoke test e, em algumas etapas, por roteiros automatizados no navegador. Não houve teste com leitor de tela nem em dispositivos físicos.

## Responsabilidade

As ferramentas de IA atuaram como apoio. A responsabilidade pelas decisões técnicas, pela validação das alterações e pela entrega final é da desenvolvedora.
