"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AvailabilityTimeline } from "@/components/availability-timeline";
import { Icon } from "@/components/ui/icon";
import { occupiedIntervals, overlaps, type Room } from "@/lib/availability";
import { ApiError, apiRequest } from "@/lib/api-client";
import {
    checkPeriod,
    formatDuration,
    RESERVATION_RULES,
    reservationPayload,
    type Reservation,
} from "@/lib/reservations";
import { useDayAvailability } from "@/lib/use-day-availability";

export function ReservationForm({
    rooms,
    roomId: initialRoomId,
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

    const [failure, setFailure] = useState
    <{
        status?: number;
        message: string;
    } | null>(null);

    const [roomId, setRoomId] = useState(initialRoomId);
    const [date, setDate] = useState(day < today ? today : day);
    const [start, setStart] = useState("09:00");
    const [end, setEnd] = useState("10:00");
    const [now, setNow] = useState(() => Date.now());
    const availability = useDayAvailability(roomId, date);

    useEffect(() => {
        dialog.current?.showModal();
        const clock = setInterval(() => setNow(Date.now()), 30000);
        return () => clearInterval(clock);
    }, []);

    const activeRooms = rooms.filter((room) => room.is_active);
    const room = activeRooms.find((item) => String(item.id) === roomId);
    const period = checkPeriod(date, start, end, now);
    const inactive = availability.data?.is_active === false;
    const conflict =
        !period.problem &&
        !!availability.data &&
        overlaps(
            occupiedIntervals(availability.data),
            period.startAt,
            period.endAt,
        );
    const blocked = busy || !room || !!period.problem || conflict || inactive;

    // Após um erro 409, aguarda a disponibilidade atualizada antes de definir a mensagem.
    const showFailure =
        failure &&
        !conflict &&
        !(failure.status === 409 && availability.loading);

    // Qualquer alteração invalida a resposta anterior da API.
    const edit =
        (setValue: (value: string) => void) =>
            (event: { target: { value: string } }) => {
                setValue(event.target.value);
                setFailure(null);
                setNow(Date.now());
            };

    async function submit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (submitting.current || blocked) return;

        submitting.current = true;
        setBusy(true);
        setFailure(null);

        try {
            const result = await apiRequest<Reservation>("/api/reservations", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(reservationPayload(roomId, date, start, end)),
            });

            onCreated(result);
        } catch (error) {
            if (error instanceof ApiError && error.status === 401) {
                router.replace("/login");
                return;
            }

            if (error instanceof ApiError) {
                setFailure({ status: error.status, message: error.message });
                // Outra pessoa pode ter reservado o horário desde a última consulta.
                if (error.status === 409) availability.refresh();
            } else {
                setFailure({
                    message:
                        "Não foi possível confirmar a reserva. Consulte suas reservas antes de tentar novamente.",
                });
            }
        } finally {
            submitting.current = false;
            setBusy(false);
        }
    }

    return (
        <dialog
            className="reservation-dialog booking-dialog"
            ref={dialog}
            aria-labelledby="new-reservation-title"
            aria-describedby="new-reservation-description"
            onCancel={(event) => {
                if (busy) event.preventDefault();
                else onClose();
            }}
            // Navegadores ignoram preventDefault ao repetir Escape: reabre o modal durante o envio.
            onClose={() => {
                if (submitting.current) dialog.current?.showModal();
            }}
        >
            <header className="booking-header">
                <span className="booking-header-icon">
                    <Icon name="calendarPlus" />
                </span>
                <div>
                    <h2 id="new-reservation-title">Nova reserva</h2>
                    <p id="new-reservation-description">
                        Selecione uma sala e encontre o melhor horário para a sua reunião.
                    </p>
                </div>
                <button
                    type="button"
                    className="booking-close"
                    aria-label="Fechar nova reserva"
                    disabled={busy}
                    onClick={onClose}
                >
                    <Icon name="close" />
                </button>
            </header>

            <form onSubmit={submit} aria-busy={busy}>
                <div className="booking-body reservation-form">
                    <div className="booking-room">
                        <label htmlFor="reservation-room">Sala</label>
                        <div className="booking-room-field">
                            <Icon name="room" />
                            <select
                                id="reservation-room"
                                value={roomId}
                                onChange={edit(setRoomId)}
                                aria-describedby="reservation-room-details"
                                required
                                disabled={busy}
                            >
                                {activeRooms.map((item) => (
                                    <option key={item.id} value={item.id}>
                                        {item.name}
                                    </option>
                                ))}
                            </select>
                        </div>
                        {room && (
                            <p id="reservation-room-details" className="booking-room-details">
                                <span>
                                    <Icon name="users" />
                                    Até {room.capacity}{" "}
                                    {room.capacity === 1 ? "pessoa" : "pessoas"}
                                </span>
                                <span>
                                    {room.location}
                                    {room.number ? ` · Nº ${room.number}` : ""}
                                </span>
                            </p>
                        )}
                    </div>
                    
                    <label htmlFor="reservation-date">
                        Data
                        <input
                            id="reservation-date"
                            type="date"
                            min={today}
                            value={date}
                            onChange={edit(setDate)}
                            required
                            disabled={busy}
                        />
                    </label>

                    <div className="time-fields">
                        <label htmlFor="reservation-start">
                            Início
                            <input
                                id="reservation-start"
                                type="time"
                                min={RESERVATION_RULES.opening}
                                max="19:30"
                                value={start}
                                onChange={edit(setStart)}
                                aria-describedby="reservation-duration"
                                required
                                disabled={busy}
                            />
                        </label>

                        <label htmlFor="reservation-end">
                            Término
                            <input
                                id="reservation-end"
                                type="time"
                                min="07:30"
                                max={RESERVATION_RULES.closing}
                                value={end}
                                onChange={edit(setEnd)}
                                aria-describedby="reservation-duration"
                                required
                                disabled={busy}
                            />
                        </label>
                    </div>

                    <div
                        id="reservation-duration"
                        className="booking-duration"
                        aria-live="polite"
                    >
                        <Icon name="stopwatch" />
                        <div>
                            <p>
                                Duração da reserva:{" "}
                                <strong>
                                    {period.minutes === null
                                        ? "—"
                                        : formatDuration(period.minutes)}
                                </strong>
                            </p>
                            {period.problem && (
                                <p className="booking-duration-problem">{period.problem}</p>
                            )}
                        </div>
                    </div>

                    <AvailabilityTimeline
                        day={date}
                        data={availability.data}
                        loading={availability.loading}
                        error={availability.error}
                        selection={period.minutes === null ? null : period}
                        onRefresh={() => {
                            setFailure(null);
                            availability.refresh();
                        }}
                    />
                    {conflict && (
                        <div className="booking-alert" role="alert">
                            <Icon name="unavailable" />
                            <div>
                                <strong>Horário indisponível</strong>
                                <p>
                                    Esta sala já possui uma reserva no período selecionado.
                                    Escolha outro horário para continuar.
                                </p>
                            </div>
                        </div>
                    )}
                    {showFailure && (
                        <div className="booking-alert" role="alert">
                            <Icon name="alert" />
                            <div>
                                <strong>Reserva não confirmada</strong>
                                <p>{failure.message}</p>
                            </div>
                        </div>
                    )}
                    <section
                        className="booking-rules"
                        aria-labelledby="booking-rules-title"
                    >
                        <h3 id="booking-rules-title">Orientações para reserva</h3>
                        <ul>
                            <li>
                                <Icon name="clock" />
                                Horário de funcionamento: das 07h às 20h — Teresina (UTC−3).
                            </li>
                            <li>
                                <Icon name="stopwatch" />
                                Duração: entre 30 minutos e 4 horas.
                            </li>
                            <li>
                                <Icon name="calendar" />
                                Limite: até {RESERVATION_RULES.maxActiveFuture} reservas futuras
                                ativas por pessoa.
                            </li>
                        </ul>
                    </section>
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
                        disabled={blocked}
                        data-loading={busy || undefined}
                    >
                        {busy && <span className="spinner" aria-hidden="true" />}
                        {busy ? "Confirmando…" : "Confirmar reserva"}
                    </button>
                </footer>
            </form>
        </dialog>
    );
}
