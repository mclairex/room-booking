# Registro de Utilização de Inteligência Artificial

## 1. Objetivo

Este documento registra as contribuições relevantes de ferramentas de inteligência artificial durante o planejamento, desenvolvimento, revisão e documentação do Sala Livre.

A utilização dessas ferramentas tem como objetivo auxiliar na produtividade, organização e qualidade do desenvolvimento.

## 2. Diretrizes de utilização

- As sugestões geradas por IA deverão ser analisadas antes de sua incorporação ao projeto.
- Alterações relevantes deverão passar por revisão humana.
- Decisões técnicas deverão possuir justificativas documentadas.
- Código gerado ou modificado deverá ser validado por meio de revisão e testes.
- Credenciais, informações sensíveis e segredos não deverão ser compartilhados com ferramentas de IA.
- Resultados de testes não deverão ser registrados como aprovados sem execução efetiva.
- Contribuições relevantes deverão ser registradas neste documento.

## 3. Ferramentas

| Ferramenta | Finalidade |
|---|---|
| ChatGPT | Planejamento, estudo de conceitos, análise de requisitos e elaboração inicial da documentação. |
| Codex | Ferramenta prevista para auxílio na implementação, revisão e testes. |
| Claude Code | Ferramenta prevista para análise técnica, auxílio na implementação e documentação. |

A inclusão de uma ferramenta nesta seção não significa que ela já tenha sido utilizada na implementação do código.

## 4. Histórico de contribuições

### 05/12/2026 — Planejamento inicial

**Ferramenta:** ChatGPT

**Categoria:** Planejamento e documentação.

**Contribuições:**

- Auxílio na interpretação dos requisitos do desafio técnico.
- Sugestão da stack tecnológica.
- Discussão da modelagem inicial de dados.
- Discussão sobre status e disponibilidade das salas.
- Planejamento das etapas de desenvolvimento.
- Orientação sobre configuração do Monorepo.
- Definição preliminar da estratégia de utilização de agentes.
- Elaboração inicial dos documentos de requisitos, arquitetura, decisões técnicas e acompanhamento de tarefas.

**Validação:** Revisão e aprovação da desenvolvedora pendentes para os documentos e decisões ainda não consolidados.

### 06/12/2026 — Organização do Alembic no backend

**Ferramenta:** Codex.

**Categoria:** Implementação / Revisão / Documentação.

**Objetivo:** Alinhar a localização do Alembic à estrutura prevista em `docs/architecture.md`.

**Contribuição:** Após autorização da desenvolvedora, movimentação de `alembic/` e `alembic.ini` da raiz para `backend/`. Ajuste de `prepend_sys_path` para `%(here)s`, referenciando o diretório da configuração independentemente do diretório de execução.

**Arquivos afetados:** `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/README`, `backend/alembic/script.py.mako` e `docs/ai-usage.md`. O diretório vazio `versions/` foi preservado na movimentação.

**Validação:** Comandos `alembic history` e `alembic heads` executados com sucesso a partir de `backend/` e da raiz (com `-c backend/alembic.ini`). Saída vazia, esperada por ainda não existirem migrations. Nenhum teste automatizado foi executado.

**Observações:** Sem conexão ao banco, geração ou aplicação de migrations. A URL de banco permanece como exemplo e `target_metadata` ainda não está configurado. Nenhum commit ou push foi realizado.

## 5. Modelo de registro

### DD/MM/AAAA — Título da atividade

**Ferramenta:** Nome da ferramenta utilizada.

**Categoria:** Planejamento / Implementação / Revisão / Testes / Documentação.

**Objetivo:** Descrição da atividade realizada.

**Contribuição:** Descrição objetiva da participação da ferramenta.

**Arquivos afetados:** Arquivos criados ou modificados.

**Validação:** Revisões, alterações e testes efetivamente realizados.

**Observações:** Limitações ou decisões relevantes, quando aplicável.

## 6. Responsabilidades

A responsabilidade pelas decisões técnicas, validação das alterações e entrega final permanece com a desenvolvedora.

As ferramentas de inteligência artificial atuam como recursos auxiliares no processo de desenvolvimento.

## 7. Transparência

O README principal deverá apresentar um resumo da utilização de inteligência artificial e referenciar este documento para consulta das contribuições detalhadas.
