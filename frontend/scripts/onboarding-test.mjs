// Tour steps per role and per-user persistence. Node strips the TypeScript types.
import assert from "node:assert/strict";
import { test } from "node:test";
import { hasSeenTour, markTourSeen, tourSteps } from "../lib/onboarding.ts";

const targets = (role) => tourSteps(role).map((step) => step.target);

function useStorage(storage) {
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    value: storage,
  });
}

test("usuário comum não vê a etapa do painel de controle", () => {
  assert.deepEqual(targets("user"), [
    "new-reservation",
    "calendar",
    "nav-rooms",
    "nav-reservations",
  ]);
});

test("admin vê o painel de controle como última etapa", () => {
  assert.deepEqual(targets("admin"), [...targets("user"), "nav-admin"]);
});

test("usuários no mesmo navegador não compartilham o estado", () => {
  const items = new Map();
  useStorage({
    getItem: (key) => items.get(key) ?? null,
    setItem: (key, value) => items.set(key, value),
  });

  markTourSeen(1);

  assert.equal(hasSeenTour(1), true);
  assert.equal(hasSeenTour(2), false);
});

test("localStorage bloqueado não gera erro", () => {
  const blocked = () => {
    throw new Error("SecurityError");
  };
  useStorage({ getItem: blocked, setItem: blocked });

  assert.doesNotThrow(() => markTourSeen(1));
  assert.equal(hasSeenTour(1), false);
});
