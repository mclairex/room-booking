"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { Room } from "@/lib/availability";
import { ApiError, apiRequest } from "@/lib/api-client";
import { roomPayload } from "@/lib/rooms";
import { Icon } from "@/components/ui/icon";

type RoomField = "name" | "capacity" | "location";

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
  const [fieldErrors, setFieldErrors] = useState<
    Partial<Record<RoomField, string>>
  >({});
  const [name, setName] = useState(room?.name ?? "");
  const [location, setLocation] = useState(room?.location ?? "");
  const [capacity, setCapacity] = useState(String(room?.capacity ?? 4));

  const editing = !!room;
  const validCapacity =
    Number.isInteger(Number(capacity)) && Number(capacity) > 0;
  const incomplete = !name.trim() || !location.trim() || !validCapacity;

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;

    const form = event.currentTarget;
    const payload = roomPayload(new FormData(form));
    const errors: Partial<Record<RoomField, string>> = {};

    if (!payload.name.trim()) errors.name = "O nome da sala é obrigatório.";
    if (!Number.isInteger(payload.capacity) || payload.capacity <= 0)
      errors.capacity = "Informe uma capacidade maior que zero.";
    if (!payload.location.trim())
      errors.location = "Informe a localização da sala.";
    if (Object.keys(errors).length) {
      setFieldErrors(errors);
      setError("");

      const first = Object.keys(errors)[0] as RoomField;
      (form.elements.namedItem(first) as HTMLInputElement)?.focus();
      return;
    }

    setFieldErrors({});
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
        editing
          ? "Sala atualizada com sucesso."
          : `Sala cadastrada com sucesso! A sala ${result.name} está disponível para novas reservas.`,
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
      className="reservation-dialog booking-dialog"
      ref={dialog}
      aria-labelledby="room-form-title"
      aria-describedby="room-form-description"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
    >
      <header className="booking-header">
        <span className="booking-header-icon">
          <Icon name="door" />
        </span>
        <div>
          <h2 id="room-form-title">
            {editing ? "Editar sala" : "Cadastrar sala"}
          </h2>
          <p id="room-form-description">
            {editing
              ? "Ajuste os dados desta sala. O status atual é preservado."
              : "Preencha as informações para disponibilizar uma nova sala na agenda."}
          </p>
        </div>
        <button
          type="button"
          className="booking-close"
          aria-label="Fechar formulário de sala"
          disabled={busy}
          onClick={onClose}
        >
          <Icon name="close" />
        </button>
      </header>

      <form onSubmit={submit} aria-busy={busy}>
        <div className="booking-body reservation-form">
          <label htmlFor="room-name">
            <span>
              Nome da sala <span className="required-asterisk">*</span>
            </span>
            <input
              id="room-name"
              name="name"
              type="text"
              placeholder="Ex.: Sala de reuniões"
              maxLength={150}
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
              disabled={busy}
              aria-invalid={!!fieldErrors.name}
              aria-describedby={
                fieldErrors.name ? "room-name-error" : undefined
              }
            />
            {fieldErrors.name && (
              <p className="field-error" id="room-name-error">
                {fieldErrors.name}
              </p>
            )}
          </label>
          <div className="room-form-row">
            <label htmlFor="room-number">
              Número (opcional)
              <input
                id="room-number"
                name="number"
                type="text"
                placeholder="Ex.: 204"
                maxLength={20}
                defaultValue={room?.number ?? ""}
                disabled={busy}
              />
            </label>
            <label htmlFor="room-capacity">
              <span>
                Capacidade <span className="required-asterisk">*</span>
              </span>
              <div className="booking-room-field room-capacity-field">
                <Icon name="users" />
                <input
                  id="room-capacity"
                  name="capacity"
                  type="number"
                  min={1}
                  max={2147483647}
                  value={capacity}
                  onChange={(event) => setCapacity(event.target.value)}
                  required
                  disabled={busy}
                  aria-invalid={!!fieldErrors.capacity}
                  aria-describedby={
                    fieldErrors.capacity ? "room-capacity-error" : undefined
                  }
                />
                <span className="unit-suffix">pessoas</span>
              </div>
              {fieldErrors.capacity && (
                <p className="field-error" id="room-capacity-error">
                  {fieldErrors.capacity}
                </p>
              )}
            </label>
          </div>
          <label htmlFor="room-location">
            <span>
              Localização <span className="required-asterisk">*</span>
            </span>
            <div className="booking-room-field">
              <Icon name="mapPin" />
              <input
                id="room-location"
                name="location"
                type="text"
                placeholder="Ex.: 2º andar, bloco A"
                maxLength={255}
                value={location}
                onChange={(event) => setLocation(event.target.value)}
                required
                disabled={busy}
                aria-invalid={!!fieldErrors.location}
                aria-describedby={
                  fieldErrors.location ? "room-location-error" : undefined
                }
              />
            </div>
            {fieldErrors.location && (
              <p className="field-error" id="room-location-error">
                {fieldErrors.location}
              </p>
            )}
          </label>
          {!editing && (
            <div className="room-status-card">
              <Icon name="check" />
              <div>
                <strong>
                  Disponibilidade
                  <span className="room-status-badge">Ativa</span>
                </strong>
                <p>A sala estará disponível para reservas após o cadastro.</p>
              </div>
            </div>
          )}
          {error && (
            <div className="booking-alert" role="alert">
              <Icon name="alert" />
              <div>
                <strong>Não foi possível salvar a sala</strong>
                <p>{error}</p>
              </div>
            </div>
          )}
        </div>
        <footer className="booking-footer">
          <button
            type="button"
            className="outline-button"
            disabled={busy}
            onClick={onClose}
          >
            Cancelar
          </button>
          <button
            type="submit"
            className="primary-button"
            disabled={busy || incomplete}
            data-loading={busy || undefined}
          >
            {busy ? (
              <span className="spinner" aria-hidden="true" />
            ) : (
              <Icon name="plus" />
            )}
            {busy
              ? "Salvando…"
              : editing
                ? "Salvar alterações"
                : "Cadastrar sala"}
          </button>
        </footer>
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
      const result = await apiRequest<Room>(
        `/api/rooms/${room.id}/deactivate`,
        {
          method: "PATCH",
        },
      );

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
      className="reservation-dialog booking-dialog"
      aria-labelledby="deactivate-room-title"
      aria-describedby="deactivate-room-description"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
    >
      <header className="booking-header">
        <span className="booking-header-icon booking-header-icon-danger">
          <Icon name="warning" />
        </span>
        <div>
          <h2 id="deactivate-room-title">Desativar {room.name}?</h2>
          <p id="deactivate-room-description">
            Esta sala deixará de estar disponível para novas reservas.
          </p>
        </div>
        <button
          type="button"
          className="booking-close"
          aria-label="Fechar"
          disabled={busy}
          onClick={onClose}
        >
          <Icon name="close" />
        </button>
      </header>
      <div className="booking-body">
        <div className="deactivate-info">
          <h3>O que acontece após a desativação?</h3>
          <ul>
            <li>
              <Icon name="calendarX" />
              Novas reservas não serão permitidas.
            </li>
            <li className="is-positive">
              <Icon name="calendarCheck" />
              As reservas existentes continuarão válidas.
            </li>
            <li>
              <Icon name="clock" />
              O histórico será preservado.
            </li>
          </ul>
        </div>
        <div className="booking-alert booking-alert-warning" role="alert">
          <Icon name="alert" />
          <div>
            <strong>Atenção</strong>
            <p>Esta ação não poderá ser desfeita pela interface.</p>
          </div>
        </div>
        {error && (
          <div className="booking-alert" role="alert">
            <Icon name="alert" />
            <div>
              <strong>Não foi possível desativar a sala</strong>
              <p>{error}</p>
            </div>
          </div>
        )}
      </div>
      <footer className="booking-footer">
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
          className="primary-button danger-button"
          disabled={busy}
          data-loading={busy || undefined}
          onClick={deactivate}
        >
          {busy ? (
            <span className="spinner" aria-hidden="true" />
          ) : (
            <Icon name="unavailable" />
          )}
          {busy ? "Desativando…" : "Desativar sala"}
        </button>
      </footer>
    </dialog>
  );
}
