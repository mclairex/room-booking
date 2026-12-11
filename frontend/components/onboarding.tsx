"use client";

import { useEffect, useState } from "react";
import { driver } from "driver.js";
import type { User } from "@/lib/auth-server";
import { hasSeenTour, markTourSeen, tourSteps } from "@/lib/onboarding";

type Props = {
  user: User;
  /** O usuário pediu o tour (pelo convite ou pelo menu do perfil). */
  active: boolean;
  /** A tela da agenda terminou de carregar e pode ser destacada. */
  ready: boolean;
  onStart: () => void;
  /** Precisa ser estável (useCallback), senão o tour reinicia a cada render. */
  onEnd: () => void;
};

export function Onboarding({ user, active, ready, onStart, onEnd }: Props) {
  // Ler o localStorage já no estado inicial é seguro porque o Workspace só
  // renderiza esta árvore no navegador (ele espera a data de hoje).
  const [invited, setInvited] = useState(() => !hasSeenTour(user.id));

  useEffect(() => {
    if (!active || !ready) return;

    // Elementos ausentes (ex.: calendário sem salas) ficam fora do tour e da
    // contagem de etapas.
    const steps = tourSteps(user.role).flatMap((step) => {
      const element = document.querySelector(`[data-tour="${step.target}"]`);
      return element
        ? [
            {
              element,
              popover: {
                title: step.title,
                description: step.description,
              },
            },
          ]
        : [];
    });
    if (!steps.length) {
      onEnd();
      return;
    }

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;

    const tour = driver({
      steps,
      animate: !reducedMotion,
      smoothScroll: !reducedMotion,
      // O tour só apresenta: o elemento destacado não pode ser acionado.
      disableActiveInteraction: true,
      // Evita dispensar o tour com um clique acidental no fundo.
      overlayClickBehavior: "none",
      overlayColor: "#0b1a11",
      overlayOpacity: 0.65,
      stagePadding: 6,
      stageRadius: 12,
      popoverClass: "sala-tour",
      showProgress: true,
      progressText: "{{current}} de {{total}}",
      prevBtnText: "Anterior",
      nextBtnText: "Próximo",
      doneBtnText: "Concluir",
      closeBtnLabel: "Pular tour",
      // Reaproveita o botão "×" da biblioteca como "Pular tour" no rodapé.
      onPopoverRender: ({ wrapper, title, progress, footer, closeButton }) => {
        closeButton.textContent = "Pular tour";
        footer.prepend(closeButton);
        wrapper.insertBefore(progress, title);
      },
      onDestroyed: (_element, _step, { reason }) => {
        // "api" é o destroy() da limpeza abaixo (ex.: logout no meio do tour):
        // o usuário não concluiu nem dispensou, então nada é registrado.
        if (reason === "api") return;
        markTourSeen(user.id);
        setInvited(false);
        onEnd();
      },
    });
    tour.drive();

    // O driver.js mexe no DOM fora do React; é preciso desfazer ao desmontar.
    return () => tour.destroy();
  }, [active, ready, user.id, user.role, onEnd]);

  if (!invited || active) return null;

  return (
    <aside className="card tour-invite" aria-labelledby="tour-invite-title">
      <h2 id="tour-invite-title">Conheça o sistema</h2>
      <p>Um tour rápido pelas funções principais.</p>
      <div>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => {
            markTourSeen(user.id);
            setInvited(false);
          }}
        >
          Agora não
        </button>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          onClick={onStart}
        >
          Iniciar tour
        </button>
      </div>
    </aside>
  );
}
