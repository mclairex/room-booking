import { Workspace } from "@/components/workspace";
import { currentUser } from "@/lib/auth-server";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import "driver.js/dist/driver.css";
import "./workspace.css";
import "./reservation-dialog.css";
import "./onboarding.css";

export default function AgendaPage() {
  return (
    <Suspense
      fallback={
        <main className="workspace-loading">Verificando seu acesso…</main>
      }
    >
      <AuthenticatedAgenda />
    </Suspense>
  );
}

async function AuthenticatedAgenda() {
  let user;
  try {
    user = await currentUser();
  } catch {
    return (
      <main className="workspace-loading">
        <div>
          <p>
            Não foi possível verificar seu acesso. Tente novamente em instantes.
          </p>
          <a href="/agenda">Tentar novamente</a>
        </div>
      </main>
    );
  }
  if (!user) redirect("/login");
  return <Workspace user={user} />;
}
