import { NextRequest, NextResponse } from "next/server";
import { authenticatedProxy } from "@/lib/backend-proxy";
import { isSameOrigin } from "@/lib/request-origin";

export async function PUT(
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
      { detail: "Sala não encontrada." },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  let data: unknown;
  try {
    data = await request.json();
  } catch {
    return NextResponse.json(
      { detail: "Confira os dados da sala." },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }
  return authenticatedProxy(`/rooms/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
