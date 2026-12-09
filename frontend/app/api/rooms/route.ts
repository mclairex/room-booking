import { roomProxy } from "@/lib/room-proxy";

export async function GET() {
  return roomProxy("/rooms");
}
