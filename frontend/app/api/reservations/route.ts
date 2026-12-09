import { NextRequest, NextResponse } from "next/server";
import { authenticatedProxy } from "@/lib/backend-proxy";
import { isSameOrigin } from "@/lib/request-origin";

export async function GET(request: NextRequest) {
  return authenticatedProxy(`/reservations?${request.nextUrl.searchParams}`);
}

export async function POST(request: NextRequest) {
  if (!isSameOrigin(request))
    return NextResponse.json(
      { detail: "Atualize a página e tente novamente." },
      { status: 403, headers: { "Cache-Control": "no-store" } },
    );
  let data: unknown;
  try {
    data = await request.json();
  } catch {
    return NextResponse.json(
      { detail: "Confira os dados da reserva." },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }
  return authenticatedProxy("/reservations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
