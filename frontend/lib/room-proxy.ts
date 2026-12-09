import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { backendFetch, SESSION_COOKIE } from "./auth-server";

export async function roomProxy(path: string) {
  const json = (body: unknown, status: number) =>
    NextResponse.json(body, {
      status,
      headers: { "Cache-Control": "no-store" },
    });
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token)
    return json({ detail: "Entre na sua conta para continuar." }, 401);
  try {
    const response = await backendFetch(path, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (response.status >= 500)
      return json(
        {
          detail:
            "Não foi possível consultar as salas. Tente novamente em instantes.",
        },
        503,
      );
    const body = await response.json();
    return json(body, response.status);
  } catch {
    return json(
      {
        detail:
          "Não foi possível conectar ao serviço. Tente novamente em instantes.",
      },
      503,
    );
  }
}
