"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { Room } from "@/lib/availability";
import { ApiError, apiRequest } from "@/lib/api-client";
import { roomPayload } from "@/lib/rooms";

export function RoomForm({
  room,
  onClose,
  onSaved,
}: {
  room: Room | null;
  onClose: () => void;
  onSaved: (room: Room, notice: string) => void;
}) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const submitting = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const editing = !!room;
  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;
    const payload = roomPayload(new FormData(event.currentTarget));
    submitting.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await apiRequest<Room>(
        editing ? `/api/rooms/${room.id}` : "/api/rooms",
        {
          method: editing ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
      );
      onSaved(
        result,
        editing ? "Sala atualizada com sucesso." : "Sala cadastrada e já disponível para reservas.",
      );
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        router.replace("/login");
        return;
      }
      setError(
        error instanceof ApiError
          ? error.message
          : "Não foi possível salvar a sala. Atualize a lista antes de tentar novamente.",
      );
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }

  return (
    <dialog
      className="reservation-dialog"
      ref={dialog}
      aria-labelledby="room-form-title"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
    >
      <div className="dialog-heading">
        <span className="form-eyebrow">
          {editing ? "EDITAR SALA" : "NOVA SALA"}
        </span>
        <button
          type="button"
          aria-label="Fechar formulário de sala"
          disabled={busy}
          onClick={onClose}
        >
          ×
        </button>
      </div>
      <h2 id="room-form-title">
        {editing ? "Ajuste os dados desta sala." : "Um novo espaço para reunir pessoas."}
      </h2>
      <p>
        {editing
          ? "O status da sala é preservado nesta edição."
          : "A sala é cadastrada ativa e já aparece na agenda."}
      </p>
      <form className="reservation-form" onSubmit={submit} aria-busy={busy}>
        <label htmlFor="room-name">
          Nome
          <input
            id="room-name"
            name="name"
            type="text"
            maxLength={150}
            defaultValue={room?.name ?? ""}
            required
            disabled={busy}
          />
        </label>
        <label htmlFor="room-number">
          Número (opcional)
          <input
            id="room-number"
            name="number"
            type="text"
            maxLength={20}
            defaultValue={room?.number ?? ""}
            disabled={busy}
          />
        </label>
        <label htmlFor="room-capacity">
          Capacidade
          <input
            id="room-capacity"
            name="capacity"
            type="number"
            min={1}
            max={2147483647}
            defaultValue={room?.capacity ?? 4}
            required
            disabled={busy}
          />
        </label>
        <label htmlFor="room-location">
          Localização
          <input
            id="room-location"
            name="location"
            type="text"
            maxLength={255}
            defaultValue={room?.location ?? ""}
            required
            disabled={busy}
          />
        </label>
        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="primary-button" disabled={busy}>
          {busy ? "Salvando…" : editing ? "Salvar alterações" : "Cadastrar sala"}
        </button>
      </form>
    </dialog>
  );
}

export function DeactivateRoomDialog({
  room,
  onClose,
  onDeactivated,
}: {
  room: Room;
  onClose: () => void;
  onDeactivated: (room: Room) => void;
}) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const submitting = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function deactivate() {
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await apiRequest<Room>(`/api/rooms/${room.id}/deactivate`, {
        method: "PATCH",
      });
      onDeactivated(result);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        router.replace("/login");
        return;
      }
      setError(
        error instanceof ApiError
          ? error.message
          : "Não foi possível confirmar a desativação. Atualize a lista de salas antes de tentar novamente.",
      );
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }

  return (
    <dialog
      ref={dialog}
      className="reservation-dialog"
      aria-labelledby="deactivate-room-title"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
    >
      <h2 id="deactivate-room-title">Desativar {room.name}?</h2>
      <p>
        A sala deixa de aceitar novas reservas. As reservas já existentes são
        preservadas e continuam visíveis no histórico.
      </p>
      <p>Esta ação não pode ser desfeita pela interface.</p>
      {error && (
        <p className="auth-error" role="alert">
          {error}
        </p>
      )}
      <div className="cancel-dialog-actions">
        <button
          type="button"
          className="outline-button"
          disabled={busy}
          onClick={onClose}
        >
          Manter sala ativa
        </button>
        <button
          type="button"
          className="primary-button"
          disabled={busy}
          onClick={deactivate}
        >
          {busy ? "Desativando…" : "Confirmar desativação"}
        </button>
      </div>
    </dialog>
  );
}
