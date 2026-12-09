import { cookies } from "next/headers";

export const SESSION_COOKIE = "sala_livre_session";
export type User = {
  id: number;
  name: string;
  email: string;
  role: "user" | "admin";
};

export function backendFetch(path: string, init?: RequestInit) {
  const base = process.env.API_BASE_URL || "http://127.0.0.1:8001";
  return fetch(`${base.replace(/\/$/, "")}${path}`, {
    ...init,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });
}

export async function currentUser(): Promise<User | null> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return null;
  const response = await backendFetch("/auth/me", {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (response.status === 401) return null;
  if (!response.ok) throw new Error("Serviço de autenticação indisponível.");
  return response.json() as Promise<User>;
}
