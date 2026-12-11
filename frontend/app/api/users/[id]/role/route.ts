import { NextRequest, NextResponse } from "next/server";
import { authenticatedProxy } from "@/lib/backend-proxy";
import { isSameOrigin } from "@/lib/request-origin";

export async function PATCH(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> },
) {
  if (!isSameOrigin(request))
    return NextResponse.json(
      { detail: "Atualize a página e tente novamente." },
      { status: 403, headers: { "Cache-Control": "no-store" } },
    );
  const { id } = await params;
  if (!/^\d+$/.test(id))
    return NextResponse.json(
      { detail: "Usuário não encontrado." },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  let data: unknown;
  try {
    data = await request.json();
  } catch {
    return NextResponse.json(
      { detail: "Confira o perfil selecionado." },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }
  return authenticatedProxy(`/users/${id}/role`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
