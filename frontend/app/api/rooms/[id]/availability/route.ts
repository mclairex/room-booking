import { NextRequest, NextResponse } from "next/server";
import { authenticatedProxy } from "@/lib/backend-proxy";

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;
  if (!/^\d+$/.test(id))
    return NextResponse.json(
      { detail: "Sala não encontrada." },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  const query = new URLSearchParams();
  // Pass query validation to the existing backend contract, without adding new rules.
  for (const [key, value] of request.nextUrl.searchParams)
    query.append(key, value);
  return authenticatedProxy(
    `/rooms/${encodeURIComponent(id)}/availability?${query}`,
  );
}
