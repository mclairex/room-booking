// Configuração do tour de primeiro acesso e registro de quem já o viu.
import type { User } from "./auth-server";

export type TourStep = {
  /** Valor do atributo data-tour do elemento destacado. */
  target: string;
  title: string;
  description: string;
};

// A ordem do array é a ordem do tour.
export function tourSteps(role: User["role"]): TourStep[] {
  const isAdmin = role === "admin";
  const steps: TourStep[] = [
    {
      target: "new-reservation",
      title: "Nova reserva",
      description:
        "Aqui você pode solicitar uma nova reserva de sala, escolhendo a data e o horário desejados.",
    },
    {
      target: "calendar",
      title: "Calendário",
      description:
        "Consulte os horários reservados e planeje suas próximas reuniões.",
    },
    {
      target: "nav-rooms",
      title: "Salas",
      description:
        "Consulte as salas cadastradas, suas capacidades e disponibilidades.",
    },
    {
      target: "nav-reservations",
      title: isAdmin ? "Reservas" : "Minhas reservas",
      description: isAdmin
        ? "Acompanhe e gerencie as reservas de todos os usuários."
        : "Acompanhe e gerencie suas reservas em um único lugar.",
    },
  ];
  if (isAdmin)
    steps.push({
      target: "nav-admin",
      title: "Painel de Controle",
      description:
        "Veja os usuários cadastrados e altere seus perfis de acesso.",
    });
  return steps;
}

// Uma chave por usuário: contas no mesmo navegador não compartilham o estado.
// Trocar "v1" reapresenta o convite a todos, caso o tour mude muito.
const storageKey = (userId: number) => `sala-livre:onboarding:v1:${userId}`;

// O navegador pode bloquear o localStorage. Nesse caso o convite reaparece,
// mas a aplicação continua funcionando.
export function hasSeenTour(userId: number): boolean {
  try {
    return localStorage.getItem(storageKey(userId)) === "1";
  } catch {
    return false;
  }
}

export function markTourSeen(userId: number): void {
  try {
    localStorage.setItem(storageKey(userId), "1");
  } catch {}
}
