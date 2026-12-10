"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { User } from "@/lib/auth-server";
import { BUSINESS_TIMEZONE, timeLabel, type Room } from "@/lib/availability";
import { ApiError, apiGet, apiRequest } from "@/lib/api-client";
import type { Reservation, ReservationPage } from "@/lib/reservations";

const reservationDate = (value: string) =>
    new Intl.DateTimeFormat("pt-BR", {
        timeZone: BUSINESS_TIMEZONE,
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
    }).format(new Date(value));

export function ReservationList({
    user,
    rooms,
    version,
    onChanged,
}: {
    user: User;
    rooms: Room[];
    version: number;
    onChanged: () => void;
}) {
    const router = useRouter();
    const [page, setPage] = useState(1);
    const [filters, setFilters] = useState("");
    const [result, setResult] = useState<ReservationPage | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");
    const [retry, setRetry] = useState(0);
    const [cancelling, setCancelling] = useState<Reservation | null>(null);

    const isAdmin = user.role === "admin";

    useEffect(() => {
        const controller = new AbortController();
        setLoading(true);
        setError("");

        apiGet<ReservationPage>(
            `/api/reservations?page=${page}&page_size=10${filters ? `&${filters}` : ""}`,
            controller.signal,
        )
            .then(setResult)
            .catch((error) => {
                if (controller.signal.aborted) return;
                if (error instanceof ApiError && error.status === 401) {
                    router.replace("/login");
                    return;
                }

                setError(
                    error instanceof ApiError
                        ? error.message
                        : "Não foi possível carregar suas reservas.",
                );
            })
            .finally(() => {
                if (!controller.signal.aborted) setLoading(false);
            });

        return () => controller.abort();
    }, [page, filters, version, retry, router]);

    function applyFilters(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        const query = new URLSearchParams();

        for (const [key, value] of data)
            if (String(value)) query.set(key, String(value));

        setPage(1);
        setFilters(query.toString());
    }

    return (
        <section
            className="reservations-card live-rooms"
            aria-label={isAdmin ? "Reservas" : "Minhas reservas"}
        >
            <div className="reservations-header">
                <h2>{isAdmin ? "Reservas da equipe" : "Seus encontros"}</h2>
                <button
                    type="button"
                    className="outline-button reservation-refresh"
                    disabled={loading}
                    onClick={() => setRetry((value) => value + 1)}
                >
                    Atualizar reservas
                </button>
            </div>
            {isAdmin && (
                <form className="reservation-filters" onSubmit={applyFilters}>
                    <label>
                        Sala
                        <select name="room_id">
                            <option value="">Todas as salas</option>
                            {rooms.map((room) => (
                                <option value={room.id} key={room.id}>
                                    {room.name}
                                </option>
                            ))}
                        </select>
                    </label>
                    <label>
                        ID do usuário
                        <input
                            name="user_id"
                            type="number"
                            min="1"
                            max="2147483647"
                            placeholder="Todos"
                        />
                    </label>
                    <label>
                        De
                        <input type="date" name="date_from" />
                    </label>
                    <label>
                        Até
                        <input type="date" name="date_to" />
                    </label>
                    <button type="submit" className="outline-button">
                        Filtrar
                    </button>
                    <button
                        type="reset"
                        className="outline-button"
                        onClick={() => {
                            setPage(1);
                            setFilters("");
                        }}
                    >
                        Limpar
                    </button>
                </form>
            )}
            {notice && (
                <p className="preview-message" role="status">
                    {notice}
                </p>
            )}
            {loading ? (
                <p role="status">Carregando reservas…</p>
            ) : error ? (
                <div role="alert">
                    <p>{error}</p>
                    <button
                        type="button"
                        className="outline-button"
                        onClick={() => setRetry((value) => value + 1)}
                    >
                        Tentar novamente
                    </button>
                </div>
            ) : !result?.items.length ? (
                <p className="reservation-notice">
                    {filters
                        ? "Nenhuma reserva encontrada com esses filtros."
                        : "Nenhuma reserva encontrada. Seu próximo encontro pode começar pela agenda."}
                </p>
            ) : (
                <>
                    {result.items.map((reservation) => {
                        const canCancel =
                            reservation.status === "active" &&
                            Date.parse(reservation.start_at) - Date.now() >= 3600000;

                        return (
                            <article className="reservation-row" key={reservation.id}>
                                <div>
                                    <h3>
                                        {rooms.find((room) => room.id === reservation.room_id)
                                            ?.name ?? `Sala #${reservation.room_id}`}
                                    </h3>
                                    <p>
                                        {reservationDate(reservation.start_at)} ·{" "}
                                        {timeLabel(reservation.start_at)} –{" "}
                                        {timeLabel(reservation.end_at)}
                                    </p>
                                    {isAdmin && (
                                        <p>
                                            Usuário #{reservation.user_id} · Reserva #{reservation.id}
                                        </p>
                                    )}
                                </div>
                                <span
                                    className={`room-badge ${reservation.status === "cancelled" ? "inactive" : ""}`}
                                >
                                    {reservation.status === "cancelled" ? "Cancelada" : "Ativa"}
                                </span>
                                {reservation.status === "active" && (
                                    <div className="reservation-actions">
                                        <button
                                            type="button"
                                            className="outline-button"
                                            disabled={!canCancel}
                                            onClick={() => {
                                                setNotice("");
                                                setCancelling(reservation);
                                            }}
                                        >
                                            Cancelar reserva
                                        </button>
                                        {!canCancel && (
                                            <small>
                                                Cancelamento disponível até 1 hora antes do início.
                                            </small>
                                        )}
                                    </div>
                                )}
                            </article>
                        );
                    })}
                </>
            )}
            {!loading && !error && result && result.total > 0 && (
                <div className="reservation-pagination">
                    <span>
                        Página {page} de {Math.max(1, Math.ceil(result.total / 10))} ·{" "}
                        {result.total} reservas
                    </span>
                    <button
                        type="button"
                        className="outline-button"
                        disabled={page <= 1}
                        onClick={() => setPage((value) => value - 1)}
                    >
                        Anterior
                    </button>
                    <button
                        type="button"
                        className="outline-button"
                        disabled={page * 10 >= result.total}
                        onClick={() => setPage((value) => value + 1)}
                    >
                        Próxima
                    </button>
                </div>
            )}
            {cancelling && (
                <CancelReservation
                    reservation={cancelling}
                    onClose={() => setCancelling(null)}
                    onCancelled={() => {
                        setCancelling(null);
                        setNotice(
                            "Reserva cancelada. O registro continua no seu histórico.",
                        );
                        onChanged();
                    }}
                />
            )}
        </section>
    );
}

function CancelReservation({
    reservation,
    onClose,
    onCancelled,
}: {
    reservation: Reservation;
    onClose: () => void;
    onCancelled: () => void;
}) {
    const router = useRouter();
    const dialog = useRef<HTMLDialogElement>(null);
    const submitting = useRef(false);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    useEffect(() => {
        dialog.current?.showModal();
    }, []);

    async function cancel() {
        if (submitting.current) return;

        submitting.current = true;
        setBusy(true);
        setError("");

        try {
            await apiRequest(`/api/reservations/${reservation.id}/cancel`, {
                method: "PATCH",
            });

            onCancelled();
        } catch (error) {
            if (error instanceof ApiError && error.status === 401) {
                router.replace("/login");
                return;
            }

            setError(
                error instanceof ApiError
                    ? error.message
                    : "Não foi possível confirmar o cancelamento. Atualize suas reservas antes de tentar novamente.",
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
            aria-labelledby="cancel-reservation-title"
            onCancel={(event) => {
                if (busy) event.preventDefault();
                else onClose();
            }}
        >
            <h2 id="cancel-reservation-title">Cancelar este encontro?</h2>
            <p>
                {reservationDate(reservation.start_at)} ·{" "}
                {timeLabel(reservation.start_at)} – {timeLabel(reservation.end_at)}
            </p>
            <p>O horário será liberado, e a reserva permanecerá no histórico.</p>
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
                    Manter reserva
                </button>
                <button
                    type="button"
                    className="primary-button"
                    disabled={busy}
                    onClick={cancel}
                >
                    {busy ? "Cancelando…" : "Confirmar cancelamento"}
                </button>
            </div>
        </dialog>
    );
}
