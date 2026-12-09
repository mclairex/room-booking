import { NextRequest, NextResponse } from "next/server";
import { backendFetch, SESSION_COOKIE } from "@/lib/auth-server";

type Context = { params: Promise<{ action: string }> };
const json = (body: unknown, status = 200) =>
  NextResponse.json(body, { status, headers: { "Cache-Control": "no-store" } });

function clearSession(response: NextResponse) {
  response.cookies.set(SESSION_COOKIE, "", {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 0,
  });
  return response;
}

async function apiError(response: Response) {
  if (response.status >= 500)
    return json(
      {
        detail:
          "O serviço está indisponível no momento. Tente novamente em instantes.",
      },
      503,
    );
  const body = await response.json().catch(() => null);
  return json(
    {
      detail:
        body?.detail ??
        "Não foi possível concluir. Confira os dados e tente novamente.",
    },
    response.status,
  );
}

export async function POST(request: NextRequest, context: Context) {
  // Reject cross-origin form submissions, including login CSRF.
  const expectedOrigin = `${request.nextUrl.protocol}//${request.headers.get("host")}`;
  if (request.headers.get("origin") !== expectedOrigin) {
    return json({ detail: "Atualize a página e tente novamente." }, 403);
  }
  const { action } = await context.params;
  if (action === "logout") return clearSession(json({ success: true }));
  if (action !== "login" && action !== "register")
    return json({ detail: "Recurso não encontrado." }, 404);

  let data: unknown;
  try {
    data = await request.json();
  } catch {
    return json(
      { detail: "Confira os dados do formulário e tente novamente." },
      400,
    );
  }

  try {
    const response = await backendFetch(`/auth/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!response.ok) return apiError(response);
    if (action === "register") return json({ success: true }, 201);

    const token = await response.json();
    if (typeof token.access_token !== "string" || token.token_type !== "bearer")
      throw new Error("Invalid token response");
    // This reads only the lifetime of a token just issued by the backend.
    // Identity/authorization is always validated by /auth/me, never by this decoding.
    const payload = JSON.parse(
      Buffer.from(token.access_token.split(".")[1], "base64url").toString(
        "utf8",
      ),
    );
    if (!Number.isFinite(payload.exp) || payload.exp * 1000 <= Date.now())
      throw new Error("Invalid expiration");
    const result = json({ success: true });
    result.cookies.set(SESSION_COOKIE, token.access_token, {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
      path: "/",
      expires: new Date(payload.exp * 1000),
    });
    return result;
  } catch {
    return json(
      {
        detail:
          "Não conseguimos conectar ao serviço. Tente novamente em instantes.",
      },
      503,
    );
  }
}
