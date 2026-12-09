import { authenticatedProxy } from "@/lib/backend-proxy";

export async function GET() {
  return authenticatedProxy("/rooms");
}
