import assert from "node:assert/strict";

const base = new URL(process.env.FRONTEND_URL || "http://127.0.0.1:3000");
const email = process.env.TEST_EMAIL;
const password = process.env.TEST_PASSWORD;
let checks = 0;

function check(condition, message) {
  assert(condition, message);
  checks++;
}

async function request(path, init = {}) {
  return fetch(new URL(path, base), {
    ...init,
    headers: { Origin: base.origin, ...init.headers },
    signal: AbortSignal.timeout(15000),
  });
}

for (const [path, field] of [
  ["/", 'id="password"'],
  ["/cadastro", 'id="name"'],
]) {
  const response = await request(path);
  check(
    response.ok && (await response.text()).includes(field),
    `Tela indisponível: ${path}`,
  );
}
for (const path of ["/api/rooms", "/api/reservations"]) {
  const response = await request(path);
  check(
    response.status === 401,
    `Leitura sem sessão não foi bloqueada: ${path}`,
  );
}
const rejected = await request("/api/reservations", {
  method: "POST",
  headers: {
    Origin: "https://example.org",
    "Content-Type": "application/json",
  },
  body: "{}",
});
check(rejected.status === 403, "Origem indevida não foi bloqueada.");

if (email || password) {
  assert(email && password, "Defina TEST_EMAIL e TEST_PASSWORD em conjunto.");
  const login = await request("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  check(login.ok, "Não foi possível autenticar a conta de teste.");
  const setCookie = login.headers.get("set-cookie") || "";
  const cookie = setCookie.split(";")[0];
  check(/httponly/i.test(setCookie), "Cookie de sessão sem HttpOnly.");
  check(
    !(await login.text()).includes("access_token"),
    "Token exposto na resposta JSON.",
  );
  try {
    const rooms = await request("/api/rooms", { headers: { Cookie: cookie } });
    check(rooms.ok, "Não foi possível consultar as salas.");
    const list = await rooms.json();
    check(Array.isArray(list), "Formato da lista de salas inválido.");
    const reservations = await request(
      "/api/reservations?page=1&page_size=10",
      { headers: { Cookie: cookie } },
    );
    check(reservations.ok, "Não foi possível consultar as reservas.");
    const page = await reservations.json();
    check(
      Array.isArray(page.items) && Number.isInteger(page.total),
      "Formato da página de reservas inválido.",
    );
  } finally {
    const logout = await request("/api/auth/logout", {
      method: "POST",
      headers: { Cookie: cookie },
    });
    check(logout.ok, "Não foi possível encerrar a sessão de teste.");
  }
} else {
  console.log(
    "Sem TEST_EMAIL/TEST_PASSWORD: executadas apenas verificações públicas e de proteção.",
  );
}

console.log(
  `${checks} verificações aprovadas. Nenhuma reserva ou sala foi criada ou alterada.`,
);
