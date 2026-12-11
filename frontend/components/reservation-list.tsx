"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { User } from "@/lib/auth-server";
import { BUSINESS_TIMEZONE, timeLabel, type Room } from "@/lib/availability";
import { ApiError, apiGet, apiRequest } from "@/lib/api-client";
import type { Reservation, ReservationPage } from "@/lib/reservations";
import { Icon } from "@/components/ui/icon";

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
    const [users, setUsers] = useState<User[]>([]);

    const isAdmin = user.role === "admin";

    useEffect(() => {
        if (!isAdmin) return;
        const controller = new AbortController();
        apiGet<User[]>("/api/users", controller.signal)
            .then(setUsers)
            .catch(() => {});
        return () => controller.abort();
    }, [isAdmin]);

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
            className="reservations-section"
            aria-label={isAdmin ? "Reservas" : "Minhas reservas"}
        >
            {isAdmin && (
                <form className="filters reservation-filters" onSubmit={applyFilters}>
                    <label>
                        Sala
                        <select name="room_id" className="control">
                            <option value="">Todas as salas</option>
                            {rooms.map((room) => (
                                <option value={room.id} key={room.id}>
                                    {room.name}
                                </option>
                            ))}
                        </select>
                    </label>
                    <label>
                        Usuário
                        <select name="user_id" className="control">
                            <option value="">Todos os usuários</option>
                            {users.map((item) => (
                                <option value={item.id} key={item.id}>
                                    {item.name}
                                </option>
                            ))}
                        </select>
                    </label>
                    <label>
                        De
                        <input className="control" type="date" name="date_from" />
                    </label>
                    <label>
                        Até
                        <input className="control" type="date" name="date_to" />
                    </label>
                    <button type="submit" className="btn btn-outline">
                        Filtrar
                    </button>
                    <button
                        type="reset"
                        className="btn btn-ghost"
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
                <p className="preview-message page-notice" role="status">
                    {notice}
                </p>
            )}
            {loading ? (
                <p className="card empty-state" role="status">
                    Carregando reservas…
                </p>
            ) : error ? (
                <div className="card empty-state" role="alert">
                    <p>{error}</p>
                    <button
                        type="button"
                        className="btn btn-outline"
                        onClick={() => setRetry((value) => value + 1)}
                    >
                        Tentar novamente
                    </button>
                </div>
            ) : !result?.items.length ? (
                <p className="card empty-state">
                    {filters
                        ? "Nenhuma reserva encontrada com esses filtros."
                        : "Nenhuma reserva encontrada. Use “Nova reserva” para agendar um horário."}
                </p>
            ) : (
                <div className="card table-card">
                    <table className="data-table reservation-table">
                        <caption className="sr-note">
                            {isAdmin ? "Reservas da equipe" : "Suas reservas"}
                        </caption>
                        <thead>
                            <tr>
                                <th scope="col">Data e horário</th>
                                <th scope="col">Sala</th>
                                {isAdmin && <th scope="col">Usuário</th>}
                                <th scope="col">Status</th>
                                <th scope="col" className="cell-actions">
                                    Ações
                                </th>
                            </tr>
                        </thead>
                        <tbody>
                            {result.items.map((reservation) => {
                                const active = reservation.status === "active";
                                const now = Date.now();
                                const ended = Date.parse(reservation.end_at) <= now;
                                const canCancel =
                                    active && Date.parse(reservation.start_at) - now >= 3600000;

                                return (
                                    <tr
                                        key={reservation.id}
                                        className={ended || !active ? "row-muted" : undefined}
                                    >
                                        <td className="cell-main">
                                            <strong>{reservationDate(reservation.start_at)}</strong>
                                            <span className="cell-meta">
                                                <Icon name="clock" />
                                                {timeLabel(reservation.start_at)} –{" "}
                                                {timeLabel(reservation.end_at)}
                                            </span>
                                        </td>
                                        <td data-label="Sala">
                                            {rooms.find((room) => room.id === reservation.room_id)
                                                ?.name ?? `Sala #${reservation.room_id}`}
                                        </td>
                                        {isAdmin && (
                                            <td data-label="Usuário">
                                                {users.find((item) => item.id === reservation.user_id)
                                                    ?.name ?? `#${reservation.user_id}`}
                                                <span className="cell-note">
                                                    Reserva #{reservation.id}
                                                </span>
                                            </td>
                                        )}
                                        <td data-label="Status">
                                            <span
                                                className={`badge ${active ? "badge-warning" : "badge-danger"}`}
                                            >
                                                <Icon name={active ? "clock" : "close"} />
                                                {active ? "Marcada" : "Cancelada"}
                                            </span>
                                        </td>
                                        <td className="cell-actions">
                                            {!active ? null : ended ? (
                                                <span className="cell-note">Horário encerrado</span>
                                            ) : (
                                                <div className="reservation-actions">
                                                    <button
                                                        type="button"
                                                        className="btn btn-danger btn-sm"
                                                        disabled={!canCancel}
                                                        onClick={() => {
                                                            setNotice("");
                                                            setCancelling(reservation);
                                                        }}
                                                    >
                                                        Cancelar reserva
                                                    </button>
                                                    {!canCancel && (
                                                        <span className="cell-note">
                                                            Cancelamento disponível até 1 hora antes do
                                                            início.
                                                        </span>
                                                    )}
                                                </div>
                                            )}
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            )}
            {!loading && !error && result && result.total > 0 && (
                <div className="reservation-pagination">
                    <span>
                        Página {page} de {Math.max(1, Math.ceil(result.total / 10))} ·{" "}
                        {result.total} {result.total === 1 ? "reserva" : "reservas"}
                    </span>
                    <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        disabled={page <= 1}
                        onClick={() => setPage((value) => value - 1)}
                    >
                        Anterior
                    </button>
                    <button
                        type="button"
                        className="btn btn-outline btn-sm"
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
