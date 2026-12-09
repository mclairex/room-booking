"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { Room } from "@/lib/availability";
import { ApiError, apiRequest } from "@/lib/api-client";
import { reservationPayload, type Reservation } from "@/lib/reservations";

export function ReservationForm({
  rooms,
  roomId,
  day,
  today,
  onClose,
  onCreated,
}: {
  rooms: Room[];
  roomId: string;
  day: string;
  today: string;
  onClose: () => void;
  onCreated: (reservation: Reservation) => void;
}) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const submitting = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;
    const data = new FormData(event.currentTarget);
    const payload = reservationPayload(
      String(data.get("room")),
      String(data.get("date")),
      String(data.get("start")),
      String(data.get("end")),
    );
    const duration = Date.parse(payload.end_at) - Date.parse(payload.start_at);
    if (duration < 30 * 60000 || duration > 4 * 3600000) {
      setError(
        "Escolha um intervalo de 30 minutos a 4 horas, com término após o início.",
      );
      return;
    }
    submitting.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await apiRequest<Reservation>("/api/reservations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      onCreated(result);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        router.replace("/login");
        return;
      }
      setError(
        error instanceof ApiError
          ? error.message
          : "Não foi possível confirmar a reserva. Consulte suas reservas antes de tentar novamente.",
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
      aria-labelledby="new-reservation-title"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
    >
      <div className="dialog-heading">
        <span className="form-eyebrow">NOVO ENCONTRO</span>
        <button
          type="button"
          aria-label="Fechar nova reserva"
          disabled={busy}
          onClick={onClose}
        >
          ×
        </button>
      </div>
      <h2 id="new-reservation-title">Um espaço para sua próxima ideia.</h2>
      <p>Escolha a sala, a data e o horário do encontro.</p>
      <form className="reservation-form" onSubmit={submit} aria-busy={busy}>
        <label htmlFor="reservation-room">
          Sala
          <select
            id="reservation-room"
            name="room"
            defaultValue={roomId}
            required
            disabled={busy}
          >
            {rooms
              .filter((room) => room.is_active)
              .map((room) => (
                <option key={room.id} value={room.id}>
                  {room.name}
                </option>
              ))}
          </select>
        </label>
        <label htmlFor="reservation-date">
          Data
          <input
            id="reservation-date"
            name="date"
            type="date"
            min={today}
            defaultValue={day < today ? today : day}
            required
            disabled={busy}
          />
        </label>
        <div className="time-fields">
          <label htmlFor="reservation-start">
            Início
            <input
              id="reservation-start"
              name="start"
              type="time"
              min="07:00"
              max="19:30"
              defaultValue="09:00"
              required
              disabled={busy}
            />
          </label>
          <label htmlFor="reservation-end">
            Término
            <input
              id="reservation-end"
              name="end"
              type="time"
              min="07:30"
              max="20:00"
              defaultValue="10:00"
              required
              disabled={busy}
            />
          </label>
        </div>
        <p className="reservation-hint">
          Horários de Teresina (UTC−3), das 07h às 20h. Duração de 30 minutos a
          4 horas. Até três reservas ativas futuras por pessoa.
        </p>
        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="primary-button" disabled={busy}>
          {busy ? "Confirmando…" : "Confirmar reserva"}
        </button>
      </form>
    </dialog>
  );
}
