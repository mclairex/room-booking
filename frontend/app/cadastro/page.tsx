import type { Metadata } from "next";
import { AuthForm } from "@/components/auth-form";

export const metadata: Metadata = { title: "Criar conta — Sala Livre" };
export default function RegisterPage() {
  return <AuthForm key="register" mode="register" />;
}
