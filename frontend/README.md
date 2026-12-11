# Sala Livre — Frontend

Interface em Next.js, React, TypeScript e Tailwind CSS.

## Executar localmente

Na raiz do monorepo, com as dependências instaladas:

```powershell
cd frontend
npm.cmd run dev
```

Em um checkout novo, execute `npm.cmd ci` dentro de `frontend` antes de iniciar. No ambiente já instalado, não é necessário reinstalar dependências para retomar o trabalho.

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

O botão Nova reserva envia a sala e os horários à API com o fuso de Teresina (UTC−3). O modal mostra os dados da sala, a duração calculada e uma linha do tempo do dia (07h–20h), e avisa sobre horário indisponível ou período inválido antes do envio (ADR-026). A confirmação só aparece após a resposta de sucesso. A aba Minhas reservas lista os registros do usuário com paginação de dez itens, preserva canceladas e permite cancelar com confirmação. O backend valida as regras, permissões, conflitos, limite de três reservas futuras e antecedência mínima de uma hora para cancelamento. Após alterações, listagem e disponibilidade são atualizadas.

Administradores veem Reservas da equipe e podem filtrar por sala, ID de usuário e datas, além de cancelar conforme as mesmas regras. Administradores também cadastram, editam e desativam salas pela interface e usam o painel de controle para listar usuários e alterar seus papéis; essas operações continuam disponíveis no Swagger da API. O provisionamento de administrador está documentado no README principal. Se não houver salas, cadastre uma com a conta administrativa antes de testar a criação de reservas.

Se uma gravação falhar por conexão ou timeout, consulte/atualize a lista antes de repetir: a operação pode ter sido concluída no servidor. Não há repetição automática. A disponibilidade é informativa e não garante a criação de uma reserva.

## Tour de primeiro acesso

Ao entrar pela primeira vez, um convite no canto da tela oferece um tour pelas funções principais (quatro etapas para usuários, cinco para administradores). Concluir, pular, apertar Escape ou escolher "Agora não" registra a escolha por usuário no `localStorage`. O menu do perfil tem a opção "Tour pelo sistema" para repetir. Decisão e limitações na ADR-028.

Para rever o convite, apague no navegador (DevTools → Application → Local Storage) a chave `sala-livre:onboarding:v1:<id>`.

## Retomar o ambiente e testar

Na raiz do projeto, com Docker Desktop iniciado e o `.env` existente preservado:

```powershell
docker compose up -d
cd frontend
npm.cmd run dev
```

Abra http://127.0.0.1:3000. Confirme que `API_BASE_URL` corresponde à porta `API_PORT` do backend; neste ambiente ambas usam 8001. O frontend roda separadamente do Compose.

Em outro terminal, dentro de `frontend`:

```powershell
npm.cmd run test:unit
npm.cmd run test:smoke
npm.cmd run build
```

`test:unit` cobre duração, limites, horário passado, sobreposição, etapas do tour por papel e registro por usuário com o `node:test`; requer Node 22.18 ou superior, que executa TypeScript diretamente.

O smoke test verifica páginas públicas, bloqueio de leituras sem sessão e proteção de origem. Se `TEST_EMAIL` e `TEST_PASSWORD` estiverem definidos no ambiente, também testa login, sessão, listagem real de salas/reservas e logout. Use uma conta de teste e não versione essas variáveis. O script não cria ou altera salas/reservas; não substitui os testes de negócio do backend nem a revisão no navegador.

Roteiro manual: cadastrar/entrar, selecionar sala/data, criar uma reserva futura, consultá-la em Minhas reservas, cancelar e confirmar que o período reaparece livre. Testar também conflito, sala inativa, horário passado, duração inválida, limite de três futuras e cancelamento com menos de uma hora de antecedência. No perfil admin, conferir filtros e cancelamento de outra pessoa.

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
- `lib/backend-proxy.ts`: encaminhamento autenticado de leituras e gravações ao backend.
- `lib/request-origin.ts`: verificação de origem nas gravações de reservas.
- `app/api/reservations/`: listagem, criação e cancelamento autenticados.
- `components/reservation-form.tsx`: modal de criação de reserva.
- `components/availability-timeline.tsx`: linha do tempo do dia no modal.
- `components/ui/icon.tsx`: ícones compartilhados.
- `lib/onboarding.ts`: etapas do tour e registro de quem já o viu.
- `components/onboarding.tsx`: convite e execução do tour com o driver.js.
- `app/agenda/onboarding.css`: aparência do convite e do popover.
- `styles/tokens.css`: cores, espaçamentos, raios e sombras.
- `app/agenda/reservation-dialog.css`: estilos do modal; as cores vêm de `styles/tokens.css`.
- `lib/use-day-availability.ts`: consulta de disponibilidade de uma sala e data.
- `components/reservation-list.tsx`: listagem paginada, filtros administrativos e confirmação de cancelamento.
- `lib/reservations.ts`: contratos e conversão dos horários da reserva.
- `scripts/smoke-test.mjs`: verificações HTTP básicas para retomar os testes.
- `lib/api-client.ts`: leitura e erros HTTP no cliente.
- `lib/availability.ts`: tipos, fuso e derivação dos períodos ocupados.
- `lib/calendar.ts`: cálculo dos períodos e datas do calendário.

As fontes utilizam a pilha do sistema, sem download de fontes externas.
