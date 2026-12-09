# Sala Livre — Frontend

Interface em Next.js, React, TypeScript e Tailwind CSS.

## Executar localmente

Na raiz do monorepo, com as dependências instaladas:

```powershell
cd frontend
npm.cmd run dev
```

Abra http://localhost:3000. Para encerrar, pressione `Ctrl+C` no terminal.

Login e cadastro precisam do backend em execução. O servidor Next.js usa `API_BASE_URL`, com padrão local `http://127.0.0.1:8001`. Para outra porta, copie `frontend/.env.example` para `frontend/.env.local`, ajuste a URL e reinicie o frontend. Essa variável é exclusiva do servidor.

Para verificar a compilação de produção, execute dentro de `frontend`:

```powershell
npm.cmd run build
```

## Escopo atual

A raiz `/` e `/login` exibem o login funcional. `/cadastro` envia nome, e-mail e senha para a API e confirma a criação da conta; em seguida, o usuário pode entrar pelo login. As telas mantêm o design verde aprovado, com validações, mensagens de erro e estado de carregamento.

Login e cadastro ocupam toda a largura e no mínimo a altura da janela, com painéis lado a lado no desktop e empilhados no celular. Em janelas baixas ou com mensagens adicionais, a rolagem vertical mantém os campos acessíveis.

O Next.js encaminha cadastro e login ao FastAPI por rotas de servidor. O JWT fica em cookie HttpOnly, SameSite=Lax e Secure em produção, com expiração correspondente à do token. Não é enviado no JSON ao navegador nem armazenado em localStorage. Requisições POST exigem Origin da própria aplicação. `/agenda` verifica a sessão por `/auth/me` e encaminha usuários sem sessão válida ao login; a saída remove o cookie local. Logout não revoga um JWT já emitido no backend.

A conta, a sessão, as salas e a consulta de disponibilidade são reais. A agenda oferece visualizações de mês, semana e dia, seleção de sala/data e intervalos livres e ocupados, sem dados privados de terceiros. As salas incluem nome, número, capacidade, localização e estado administrativo. O estado de sala ativa é distinto da disponibilidade dos horários. Há tratamento de carregamento, erro, lista vazia e botão Atualizar dados. A data inicial utiliza `America/Fortaleza`; em telas estreitas, o calendário mantém rolagem horizontal.

As rotas Next.js de leitura usam o cookie de sessão para consultar o backend e não armazenam as respostas em cache. Como o contrato de disponibilidade é diário, o calendário consulta as datas visíveis com até quatro requisições simultâneas, cancelando consultas antigas ao trocar de sala/período. Erros de consulta não são apresentados como horários livres. A visão mensal mostra o estado do dia; dia/semana listam os intervalos livres, e o painel da data selecionada também mostra os ocupados. As leituras não formam um snapshot único do mês, e datas passadas também são exibidas.

Os dados fictícios e o formulário de reserva demonstrativo foram removidos. Criação/cancelamento de reservas, listagem das próprias reservas e operações administrativas ainda não têm interface funcional nesta etapa. A disponibilidade é informativa e não garante a criação de uma reserva.

## Organização

- `app/page.tsx`: login no endereço principal.
- `app/login/page.tsx` e `app/cadastro/page.tsx`: rotas de autenticação.
- `components/auth-form.tsx`: telas, formulários e ilustração.
- `app/api/auth/[action]/route.ts`: cadastro, login e logout no servidor Next.js.
- `lib/auth-server.ts`: comunicação com a API e validação da sessão.
- `app/globals.css`: estilos e regras responsivas.
- `app/layout.tsx`: idioma e metadados.
- `app/icon.svg`: ícone do Sala Livre.
- `app/agenda/page.tsx`: validação da sessão e entrada da agenda.
- `app/agenda/workspace.css`: estilos da área de trabalho.
- `components/workspace.tsx`: navegação, salas e calendário com dados reais.
- `app/api/rooms/`: rotas autenticadas de consulta de salas e disponibilidade.
- `lib/room-proxy.ts`: encaminhamento autenticado de consultas ao backend.
- `lib/api-client.ts`: leitura e erros HTTP no cliente.
- `lib/availability.ts`: tipos, fuso e derivação dos períodos ocupados.
- `lib/calendar.ts`: cálculo dos períodos e datas do calendário.

As fontes utilizam a pilha do sistema, sem download de fontes externas.
