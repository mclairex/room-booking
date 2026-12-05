# Sala Livre — Diretrizes para Agentes

## Contexto do projeto

O Sala Livre é um teste técnico para uma vaga de Desenvolvedor(a) Júnior na GreenWave.

O projeto é um sistema de reserva de salas de reunião organizado como um monorepo.

## Stack tecnológica

- Backend: Python 3.12, FastAPI
- Frontend: Next.js, React, TypeScript, Tailwind CSS
- Banco de dados: PostgreSQL
- ORM: SQLAlchemy
- Migrations: Alembic
- Testes: Pytest
- Infraestrutura: Docker Compose

## Fontes de verdade

- docs/requirements.md
- docs/architecture.md
- docs/decisions.md
- docs/tasks.md

## Diretrizes de desenvolvimento

- Priorize os requisitos obrigatórios em vez das funcionalidades opcionais.
- Siga KISS, YAGNI, DRY e SOLID quando fizer sentido.
- Mantenha uma separação clara de responsabilidades.
- Evite abstrações e dependências desnecessárias.
- Nunca introduza regras de negócio não documentadas.
- Nunca armazene senhas em texto puro.
- Nunca exponha credenciais ou segredos.
- Use migrations de banco de dados versionadas.
- Garanta que as regras de negócio R1 a R7 estejam testadas.
- Dê atenção especial à concorrência no banco de dados.
- Não modifique arquivos não relacionados à tarefa.

## Fluxo de trabalho do agente

1. Leia os requisitos e o código existente.
2. Analise a tarefa solicitada.
3. Proponha um plano de implementação.
4. Aguarde aprovação antes de mudanças arquiteturais significativas.
5. Implemente apenas o escopo aprovado.
6. Execute os testes relevantes.
7. Informe os arquivos modificados, as decisões tomadas, as limitações e os resultados dos testes.

## Documentação

Registre as contribuições relevantes da IA em docs/ai-usage.md.

Documente as decisões arquiteturais e os trade-offs em docs/decisions.md.

Mantenha o README consistente com a implementação real.

## Avaliação técnica

Documente decisões técnicas relevantes, suas justificativas, alternativas consideradas e respectivos trade-offs.

Priorize soluções simples, legíveis, testáveis e de fácil manutenção. Evite complexidade e abstrações desnecessárias.

Não afirme que os testes passaram a menos que eles tenham sido realmente executados.