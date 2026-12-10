"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type { User } from "@/lib/auth-server";
import {
    calendarDays,
    dateKey,
    movePeriod,
    type CalendarView,
} from "@/lib/calendar";
import {
    BUSINESS_TIMEZONE,
    occupiedIntervals,
    timeLabel,
    type Availability,
    type Room,
} from "@/lib/availability";
import { ApiError, apiGet } from "@/lib/api-client";
import { ReservationForm } from "@/components/reservation-form";
import { ReservationList } from "@/components/reservation-list";
import { DeactivateRoomDialog, RoomForm } from "@/components/room-admin";
import { Icon } from "@/components/ui/icon";

type DayResult = { data?: Availability; error?: string };
const dateLabel = (date: Date) =>
    date.toLocaleDateString("pt-BR", { day: "numeric", month: "long" });

export function Workspace({ user }: { user: User }) {
    const [today, setToday] = useState<Date | null>(null);
    useEffect(() => {
        const parts = new Intl.DateTimeFormat("en-CA", {
            timeZone: BUSINESS_TIMEZONE,
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
        }).formatToParts(new Date());
        const part = (name: string) =>
            Number(parts.find((item) => item.type === name)?.value);
        setToday(new Date(part("year"), part("month") - 1, part("day"), 12));
    }, []);
    return today ? (
        <RoomWorkspace user={user} today={today} />
    ) : (
        <main className="workspace-loading" aria-busy="true">
            Preparando sua agenda…
        </main>
    );
}

function RoomWorkspace({ user, today }: { user: User; today: Date }) {
    const router = useRouter();
    const [section, setSection] = useState<"agenda" | "rooms" | "reservations">(
        "agenda",
    );
    const [reservationOpen, setReservationOpen] = useState(false);
    const [notice, setNotice] = useState("");
    const [roomEditor, setRoomEditor] = useState<Room | "new" | null>(null);
    const [deactivatingRoom, setDeactivatingRoom] = useState<Room | null>(null);
    const [rooms, setRooms] = useState<Room[]>([]);
    const [roomsLoading, setRoomsLoading] = useState(true);
    const [roomsError, setRoomsError] = useState("");
    const [roomId, setRoomId] = useState("");
    const [retry, setRetry] = useState(0);
    const [view, setView] = useState<CalendarView>("month");
    const [selected, setSelected] = useState(today);
    const [cursor, setCursor] = useState(today);
    const [records, setRecords] = useState<Record<string, DayResult>>({});
    const [nowTs, setNowTs] = useState(() => Date.now());
    const [loggingOut, setLoggingOut] = useState(false);
    const [logoutError, setLogoutError] = useState("");
    const room = rooms.find((item) => String(item.id) === roomId);
    const days = calendarDays(cursor, view);
    const selectedKey = dateKey(selected);
    const todayKey = dateKey(today);
    const requestedDates = [
        ...new Set([selectedKey, todayKey, ...days.map(dateKey)]),
    ]
        .sort()
        .join(",");
    const resultKey = (day: string) => `${roomId}:${day}`;
    const selectedResult = records[resultKey(selectedKey)];
    const todayResult = records[resultKey(todayKey)];
    const nextFreeToday = todayResult?.data?.is_active
        ? [...todayResult.data.free_intervals]
                .filter((interval) => Date.parse(interval.end_at) > nowTs)
                .sort((a, b) => Date.parse(a.start_at) - Date.parse(b.start_at))[0]
        : undefined;
    const availableNow =
        !!nextFreeToday && Date.parse(nextFreeToday.start_at) <= nowTs;

    useEffect(() => {
        const controller = new AbortController();
        setRoomsLoading(true);
        setRoomsError("");
        apiGet<Room[]>("/api/rooms", controller.signal)
            .then((data) => {
                setRooms(data);
                setRoomId((previous) =>
                    data.some((item) => String(item.id) === previous)
                        ? previous
                        : String(
                                (data.find((item) => item.is_active) ?? data[0])?.id ?? "",
                            ),
                );
            })
            .catch((error) => {
                if (controller.signal.aborted) return;
                if (error instanceof ApiError && error.status === 401) {
                    router.replace("/login");
                    return;
                }
                setRoomsError("Não foi possível carregar as salas. Tente novamente.");
            })
            .finally(() => {
                if (!controller.signal.aborted) setRoomsLoading(false);
            });
        return () => controller.abort();
    }, [retry, router]);

    useEffect(() => {
        if (!roomId || section !== "agenda") return;
        const controller = new AbortController();
        const dates = requestedDates.split(",");
        let next = 0;
        setRecords({});
        async function worker() {
            while (!controller.signal.aborted && next < dates.length) {
                const day = dates[next++];
                let value: DayResult;
                try {
                    value = {
                        data: await apiGet<Availability>(
                            `/api/rooms/${roomId}/availability?date=${day}`,
                            controller.signal,
                        ),
                    };
                } catch (error) {
                    if (controller.signal.aborted) return;
                    if (error instanceof ApiError && error.status === 401) {
                        controller.abort();
                        router.replace("/login");
                        return;
                    }
                    value = {
                        error:
                            error instanceof ApiError
                                ? error.message
                                : "Não foi possível consultar esta data.",
                    };
                }
                if (!controller.signal.aborted)
                    setRecords((previous) => ({
                        ...previous,
                        [`${roomId}:${day}`]: value,
                    }));
            }
        }
        // The API is daily: limit concurrent reads and cancel stale requests.
        for (let index = 0; index < Math.min(4, dates.length); index++)
            void worker();
        return () => controller.abort();
    }, [roomId, requestedDates, retry, section, router]);

    async function logout() {
        setLoggingOut(true);
        setLogoutError("");
        try {
            const response = await fetch("/api/auth/logout", { method: "POST" });
            if (!response.ok) throw new Error("Logout failed");
            router.replace("/login");
            router.refresh();
        } catch {
            setLogoutError("Não foi possível sair. Tente novamente.");
            setLoggingOut(false);
        }
    }

    function chooseDay(day: Date) {
        setSelected(day);
    }
    const refresh = () => {
        setRetry((value) => value + 1);
        setNowTs(Date.now());
    };

    function dayStatus(day: string) {
        const result = records[resultKey(day)];
        if (!result) return { label: "Consultando…", kind: "pending" };
        if (result.error || !result.data)
            return { label: "Indisponível", kind: "error" };
        if (!result.data.is_active)
            return { label: "Sala inativa", kind: "inactive" };
        if (!result.data.free_intervals.length)
            return { label: "Ocupado", kind: "busy" };
        return occupiedIntervals(result.data).length
            ? { label: "Parcialmente livre", kind: "partial" }
            : { label: "Dia livre", kind: "free" };
    }

    function monthCell(day: string) {
        const status = dayStatus(day);
        if (["pending", "error", "inactive"].includes(status.kind))
            return (
                <span className={`availability-status status-${status.kind}`}>
                    {status.label}
                </span>
            );
        const data = records[resultKey(day)]?.data;
        if (!data) return null;
        if (status.kind === "free")
            return (
                <span className="calendar-event own-event">
                    <b>Dia livre</b>
                </span>
            );
        const free = data.free_intervals[0];
        if (!free)
            return (
                <span className="calendar-event">
                    <b>Ocupado o dia todo</b>
                </span>
            );
        const extra = data.free_intervals.length - 1;
        return (
            <span className="calendar-event own-event">
                <b>
                    {timeLabel(free.start_at)}–{timeLabel(free.end_at)}
                </b>
                <span>{extra > 0 ? `+${extra} livre` : "Livre"}</span>
            </span>
        );
    }

    return (
        <div className="workspace">
            <aside className="workspace-sidebar">
                <Link
                    href="/agenda"
                    className="brand-lockup workspace-brand"
                    aria-label="Sala Livre, agenda"
                >
                    <span className="brand-mark" aria-hidden="true">
                        <span />
                        <span />
                        <span />
                        <span />
                    </span>
                    <span>
                        sala<span className="brand-light">livre</span>
                        <span className="brand-period">.</span>
                    </span>
                </Link>
                <p className="sidebar-caption">ESPAÇO PARA BOAS IDEIAS</p>
                <nav aria-label="Navegação principal">
                    {(
                        [
                            ["agenda", "calendar", "Agenda"],
                            ["rooms", "room", "Salas"],
                            [
                                "reservations",
                                "calendar",
                                user.role === "admin" ? "Reservas" : "Minhas reservas",
                            ],
                        ] as const
                    ).map(([id, icon, label]) => (
                        <button
                            key={id}
                            type="button"
                            aria-current={section === id ? "page" : undefined}
                            onClick={() => setSection(id)}
                        >
                            <Icon name={icon} />
                            {label}
                        </button>
                    ))}
                </nav>
            </aside>
            <main className="workspace-main">
                <div className="workspace-topline">
                    <span>SEU ESPAÇO DE TRABALHO</span>
                    <AccountMenu
                        user={user}
                        loggingOut={loggingOut}
                        onLogout={logout}
                    />
                </div>
                {logoutError && <p role="alert">{logoutError}</p>}
                <header className="workspace-heading">
                    <div>
                        <p className="form-eyebrow">ORGANIZE. CONECTE. ACONTEÇA.</p>
                        <h1>
                            {section === "agenda"
                                ? "Dê espaço ao próximo encontro."
                                : section === "reservations"
                                    ? "Seus encontros, em um só lugar."
                                    : "O lugar certo para cada ideia."}
                        </h1>
                        <p>
                            {section === "agenda"
                                ? "Escolha uma sala e consulte os horários para reunir sua equipe."
                                : section === "reservations"
                                    ? "Acompanhe as reservas e organize seus próximos encontros."
                                    : "Conheça os espaços e encontre o melhor lugar para sua próxima conversa."}
                        </p>
                    </div>
                    <div className="workspace-header-actions">
                        <button
                            type="button"
                            className="outline-button refresh-rooms"
                            onClick={refresh}
                            disabled={roomsLoading}
                        >
                            Atualizar dados
                        </button>
                        {section === "rooms" && user.role === "admin" && (
                            <button
                                type="button"
                                className="primary-button new-room"
                                disabled={roomsLoading}
                                onClick={() => {
                                    setNotice("");
                                    setRoomEditor("new");
                                }}
                            >
                                Nova sala
                            </button>
                        )}
                        <button
                            type="button"
                            className="primary-button new-reservation"
                            disabled={
                                roomsLoading ||
                                !!roomsError ||
                                !rooms.some((room) => room.is_active)
                            }
                            onClick={() => {
                                setNotice("");
                                setReservationOpen(true);
                            }}
                        >
                            Nova reserva
                        </button>
                    </div>
                </header>
                {notice && (
                    <p className="preview-message reservation-success" role="status">
                        {notice}
                    </p>
                )}
                {section === "reservations" ? (
                    <ReservationList
                        user={user}
                        rooms={rooms}
                        version={retry}
                        onChanged={refresh}
                    />
                ) : roomsLoading ? (
                    <p className="workspace-state" role="status">
                        Carregando salas…
                    </p>
                ) : roomsError ? (
                    <div className="workspace-state" role="alert">
                        <p>{roomsError}</p>
                        <button className="outline-button" type="button" onClick={refresh}>
                            Tentar novamente
                        </button>
                    </div>
                ) : !rooms.length ? (
                    <section className="workspace-state">
                        <Icon name="room" />
                        <h2>Ainda não há salas cadastradas.</h2>
                        <p>
                            As salas aparecerão aqui quando forem cadastradas por um
                            administrador.
                        </p>
                    </section>
                ) : (
                    <>
                        {section === "rooms" ? (
                            <section
                                className="rooms-grid live-rooms"
                                aria-label="Salas cadastradas"
                            >
                                {rooms.map((item, index) => (
                                    <article className="room-preview-card" key={item.id}>
                                        <div
                                            className={`room-art room-art-${index % 4}`}
                                            aria-hidden="true"
                                        >
                                            <div className="top-view-table">
                                                <span />
                                                <span />
                                                <span />
                                                <span />
                                            </div>
                                            <span className="room-art-plant">✳</span>
                                        </div>
                                        <div className="room-preview-body">
                                            <span
                                                className={`room-badge ${item.is_active ? "" : "inactive"}`}
                                            >
                                                {item.is_active ? "Ativa" : "Inativa"}
                                            </span>
                                            <h2>{item.name}</h2>
                                            <p>
                                                {item.location}
                                                {item.number ? ` · Nº ${item.number}` : ""}
                                            </p>
                                            <p>Até {item.capacity} pessoas</p>
                                            <div className="room-preview-actions">
                                                <button
                                                    type="button"
                                                    className="outline-button"
                                                    onClick={() => {
                                                        setRoomId(String(item.id));
                                                        setSection("agenda");
                                                    }}
                                                >
                                                    Ver agenda
                                                </button>
                                                {user.role === "admin" && (
                                                    <>
                                                        <button
                                                            type="button"
                                                            className="outline-button"
                                                            onClick={() => {
                                                                setNotice("");
                                                                setRoomEditor(item);
                                                            }}
                                                        >
                                                            Editar
                                                        </button>
                                                        {item.is_active && (
                                                            <button
                                                                type="button"
                                                                className="outline-button"
                                                                onClick={() => {
                                                                    setNotice("");
                                                                    setDeactivatingRoom(item);
                                                                }}
                                                            >
                                                                Desativar
                                                            </button>
                                                        )}
                                                    </>
                                                )}
                                            </div>
                                        </div>
                                    </article>
                                ))}
                            </section>
                        ) : (
                            room && (
                                <>
                                    <section
                                        className="room-summary live-summary"
                                        aria-label="Sala selecionada"
                                    >
                                        <div className="room-summary-main">
                                            <span className="summary-icon">
                                                <Icon name="room" />
                                            </span>
                                            <div>
                                                <label htmlFor="room-filter">SALA DE REUNIÃO</label>
                                                <div className="select-container">
                                                    <select
                                                        id="room-filter"
                                                        value={roomId}
                                                        onChange={(event) => setRoomId(event.target.value)}
                                                    >
                                                        {rooms.map((item) => (
                                                            <option value={item.id} key={item.id}>
                                                                {item.name}
                                                            </option>
                                                        ))}
                                                    </select>
                                                </div>
                                                <p>
                                                    {room.capacity} pessoas · {room.location}
                                                    {room.number ? ` · Nº ${room.number}` : ""}
                                                </p>
                                            </div>
                                        </div>
                                        <div className="room-summary-status">
                                            <span
                                                className={`room-badge ${room.is_active ? "" : "inactive"}`}
                                            >
                                                {room.is_active ? "Sala ativa" : "Sala inativa"}
                                            </span>
                                            <p>
                                                {room.is_active
                                                    ? "Consulte a disponibilidade por data."
                                                    : "Esta sala não aceita novas reservas."}
                                            </p>
                                        </div>
                                    </section>
                                    <section
                                        className="status-row"
                                        aria-label="Status da sala agora"
                                    >
                                        <article className="status-card">
                                            <span className="status-card-icon">
                                                <Icon name="room" />
                                            </span>
                                            <div>
                                                <p className="form-eyebrow">DISPONIBILIDADE AGORA</p>
                                                {!todayResult ? (
                                                    <p role="status">Consultando…</p>
                                                ) : todayResult.error || !todayResult.data ? (
                                                    <p>Não foi possível consultar.</p>
                                                ) : !todayResult.data.is_active ? (
                                                    <>
                                                        <h3>Sala inativa</h3>
                                                        <p>Esta sala não aceita novas reservas.</p>
                                                    </>
                                                ) : availableNow ? (
                                                    <>
                                                        <h3>Disponível</h3>
                                                        <p>A sala está livre neste momento.</p>
                                                    </>
                                                ) : (
                                                    <>
                                                        <h3>Ocupada</h3>
                                                        <p>A sala está ocupada neste momento.</p>
                                                    </>
                                                )}
                                            </div>
                                        </article>
                                        <article className="status-card">
                                            <span className="status-card-icon">
                                                <Icon name="calendar" />
                                            </span>
                                            <div>
                                                <p className="form-eyebrow">
                                                    PRÓXIMO HORÁRIO LIVRE HOJE
                                                </p>
                                                {!todayResult ? (
                                                    <p role="status">Consultando…</p>
                                                ) : todayResult.error || !todayResult.data ? (
                                                    <p>Não foi possível consultar.</p>
                                                ) : !todayResult.data.is_active ? (
                                                    <p>Sala inativa até novo aviso.</p>
                                                ) : nextFreeToday ? (
                                                    <p>
                                                        {availableNow
                                                            ? "Até "
                                                            : `${timeLabel(nextFreeToday.start_at)} – `}
                                                        {timeLabel(nextFreeToday.end_at)}.
                                                    </p>
                                                ) : (
                                                    <p>Nenhum horário livre restante hoje.</p>
                                                )}
                                            </div>
                                        </article>
                                    </section>
                                    <div className="agenda-layout">
                                        <section
                                            className="calendar-card"
                                            aria-label="Calendário da sala"
                                        >
                                            <div className="calendar-toolbar">
                                                <div className="calendar-navigation">
                                                    <button
                                                        type="button"
                                                        aria-label="Período anterior"
                                                        onClick={() =>
                                                            setCursor(movePeriod(cursor, view, -1))
                                                        }
                                                    >
                                                        ‹
                                                    </button>
                                                    <button
                                                        type="button"
                                                        aria-label="Próximo período"
                                                        onClick={() =>
                                                            setCursor(movePeriod(cursor, view, 1))
                                                        }
                                                    >
                                                        ›
                                                    </button>
                                                    <button
                                                        type="button"
                                                        className="today-button"
                                                        onClick={() => {
                                                            setCursor(today);
                                                            setSelected(today);
                                                        }}
                                                    >
                                                        Hoje
                                                    </button>
                                                </div>
                                                <h2 aria-live="polite">
                                                    {view === "day"
                                                        ? dateLabel(cursor)
                                                        : view === "week"
                                                            ? `${dateLabel(days[0])} – ${dateLabel(days[6])}`
                                                            : cursor.toLocaleDateString("pt-BR", {
                                                                    month: "long",
                                                                    year: "numeric",
                                                                })}
                                                </h2>
                                                <div
                                                    className="calendar-views"
                                                    role="group"
                                                    aria-label="Visualização do calendário"
                                                >
                                                    {(
                                                        [
                                                            ["day", "Dia"],
                                                            ["week", "Semana"],
                                                            ["month", "Mês"],
                                                        ] as const
                                                    ).map(([value, label]) => (
                                                        <button
                                                            type="button"
                                                            key={value}
                                                            aria-pressed={view === value}
                                                            onClick={() => {
                                                                setView(value);
                                                                setCursor(selected);
                                                            }}
                                                        >
                                                            {label}
                                                        </button>
                                                    ))}
                                                </div>
                                            </div>
                                            <div className="calendar-scroll">
                                                {view === "month" ? (
                                                    <div className="month-calendar">
                                                        <div className="weekdays">
                                                            {[
                                                                "Seg",
                                                                "Ter",
                                                                "Qua",
                                                                "Qui",
                                                                "Sex",
                                                                "Sáb",
                                                                "Dom",
                                                            ].map((day) => (
                                                                <span key={day}>{day}</span>
                                                            ))}
                                                        </div>
                                                        <div className="month-grid">
                                                            {days.map((day) => {
                                                                const key = dateKey(day);
                                                                const status = dayStatus(key);
                                                                return (
                                                                    <button
                                                                        type="button"
                                                                        key={key}
                                                                        className={`calendar-day ${day.getMonth() !== cursor.getMonth() ? "outside-month" : ""} ${key === selectedKey ? "selected-day" : ""}`}
                                                                        aria-label={`${dateLabel(day)}, ${status.label}`}
                                                                        aria-pressed={key === selectedKey}
                                                                        onClick={() => chooseDay(day)}
                                                                    >
                                                                        <span
                                                                            className={`day-number ${key === dateKey(today) ? "is-today" : ""}`}
                                                                        >
                                                                            {day.getDate()}
                                                                        </span>
                                                                        {monthCell(key)}
                                                                    </button>
                                                                );
                                                            })}
                                                        </div>
                                                    </div>
                                                ) : (
                                                    <div
                                                        className={`schedule-view ${view === "week" ? "week-schedule" : "day-schedule"}`}
                                                    >
                                                        {days.map((day) => {
                                                            const key = dateKey(day);
                                                            const value = records[resultKey(key)];
                                                            return (
                                                                <div className="schedule-column" key={key}>
                                                                    <button
                                                                        type="button"
                                                                        className="schedule-date"
                                                                        aria-pressed={key === selectedKey}
                                                                        onClick={() => chooseDay(day)}
                                                                    >
                                                                        {day.toLocaleDateString("pt-BR", {
                                                                            weekday: "short",
                                                                        })}
                                                                        <strong>{day.getDate()}</strong>
                                                                    </button>
                                                                    {value?.data?.is_active ? (
                                                                        value.data.free_intervals.length ? (
                                                                            value.data.free_intervals.map(
                                                                                (interval) => (
                                                                                    <div
                                                                                        className="schedule-event own-event"
                                                                                        key={interval.start_at}
                                                                                    >
                                                                                        <strong>
                                                                                            {timeLabel(interval.start_at)} –{" "}
                                                                                            {timeLabel(interval.end_at)}
                                                                                        </strong>
                                                                                        <span>Horário livre</span>
                                                                                    </div>
                                                                                ),
                                                                            )
                                                                        ) : (
                                                                            <p className="schedule-empty">
                                                                                Sem horários livres
                                                                            </p>
                                                                        )
                                                                    ) : (
                                                                        <p className="schedule-empty">
                                                                            {dayStatus(key).label}
                                                                        </p>
                                                                    )}
                                                                </div>
                                                            );
                                                        })}
                                                    </div>
                                                )}
                                            </div>
                                            <div className="calendar-legend">
                                                <span>
                                                    <i className="legend-own" />
                                                    Livre
                                                </span>
                                                <span>
                                                    <i className="legend-busy" />
                                                    Ocupado ou parcialmente livre
                                                </span>
                                                <span>
                                                    <i className="legend-selected" />
                                                    Dia selecionado
                                                </span>
                                                <small>
                                                    Horários de Teresina (UTC−3) · A consulta não garante
                                                    a reserva.
                                                </small>
                                            </div>
                                        </section>
                                        <aside className="agenda-details">
                                            <section className="detail-card selected-date-card">
                                                <p className="form-eyebrow">SEU DIA, ORGANIZADO</p>
                                                <h2>{dateLabel(selected)}</h2>
                                                <p className="detail-subtitle">
                                                    {room.name} · Disponibilidade
                                                </p>
                                                {!selectedResult ? (
                                                    <p role="status">Consultando horários…</p>
                                                ) : selectedResult.error ? (
                                                    <div role="alert">
                                                        <p>{selectedResult.error}</p>
                                                        <button
                                                            type="button"
                                                            className="outline-button"
                                                            onClick={refresh}
                                                        >
                                                            Tentar novamente
                                                        </button>
                                                    </div>
                                                ) : (
                                                    selectedResult.data && (
                                                        <DayDetails day={selectedResult.data} />
                                                    )
                                                )}
                                                <button
                                                    type="button"
                                                    className="outline-button"
                                                    disabled={
                                                        !room.is_active ||
                                                        selectedResult?.data?.is_active === false
                                                    }
                                                    onClick={() => {
                                                        setNotice("");
                                                        setReservationOpen(true);
                                                    }}
                                                >
                                                    Reservar nesta data
                                                </button>
                                            </section>
                                            <section className="booking-tip">
                                                <span aria-hidden="true">✳</span>
                                                <h2>
                                                    Uma boa reunião
                                                    <br />
                                                    começa por aqui.
                                                </h2>
                                                <p>
                                                    Selecione uma data para conferir os intervalos livres.
                                                    A disponibilidade pode mudar após a consulta.
                                                </p>
                                            </section>
                                        </aside>
                                    </div>
                                </>
                            )
                        )}
                    </>
                )}
                {reservationOpen && (
                    <ReservationForm
                        rooms={rooms}
                        roomId={
                            room?.is_active
                                ? roomId
                                : String(rooms.find((room) => room.is_active)?.id ?? "")
                        }
                        day={selectedKey}
                        today={todayKey}
                        onClose={() => setReservationOpen(false)}
                        onCreated={(reservation) => {
                            setReservationOpen(false);
                            setNotice(
                                "Reserva confirmada! Você pode acompanhá-la em suas reservas.",
                            );
                            setRoomId(String(reservation.room_id));
                            refresh();
                        }}
                    />
                )}
                {roomEditor && (
                    <RoomForm
                        room={roomEditor === "new" ? null : roomEditor}
                        onClose={() => setRoomEditor(null)}
                        onSaved={(saved, message) => {
                            setRoomEditor(null);
                            setNotice(message);
                            setRooms((previous) =>
                                previous.some((item) => item.id === saved.id)
                                    ? previous.map((item) =>
                                            item.id === saved.id ? saved : item,
                                        )
                                    : [...previous, saved],
                            );
                            refresh();
                        }}
                    />
                )}
                {deactivatingRoom && (
                    <DeactivateRoomDialog
                        room={deactivatingRoom}
                        onClose={() => setDeactivatingRoom(null)}
                        onDeactivated={(saved) => {
                            setDeactivatingRoom(null);
                            setNotice(`${saved.name} foi desativada. As reservas existentes foram preservadas.`);
                            setRooms((previous) =>
                                previous.map((item) => (item.id === saved.id ? saved : item)),
                            );
                            refresh();
                        }}
                    />
                )}
                <footer className="workspace-footer">
                    <span>Sala Livre</span>
                    <span>Menos tempo organizando. Mais tempo fazendo acontecer.</span>
                </footer>
            </main>
        </div>
    );
}

function AccountMenu({
    user,
    loggingOut,
    onLogout,
}: {
    user: User;
    loggingOut: boolean;
    onLogout: () => void;
}) {
    const [open, setOpen] = useState(false);
    const menu = useRef<HTMLDivElement>(null);
    const roleLabel = user.role === "admin" ? "Administrador" : "Usuário";
    const firstName = user.name.split(" ")[0];

    useEffect(() => {
        if (!open) return;
        function handlePointerDown(event: PointerEvent) {
            if (!menu.current?.contains(event.target as Node)) setOpen(false);
        }
        function handleKeyDown(event: KeyboardEvent) {
            if (event.key === "Escape") setOpen(false);
        }
        document.addEventListener("pointerdown", handlePointerDown);
        document.addEventListener("keydown", handleKeyDown);
        return () => {
            document.removeEventListener("pointerdown", handlePointerDown);
            document.removeEventListener("keydown", handleKeyDown);
        };
    }, [open]);

    return (
        <div className="account-menu" ref={menu}>
            <button
                type="button"
                className="account-trigger"
                aria-haspopup="true"
                aria-expanded={open}
                onClick={() => setOpen((value) => !value)}
            >
                <span className="account-trigger-avatar" aria-hidden="true">
                    {user.name.slice(0, 2).toLocaleUpperCase("pt-BR")}
                </span>
                <span className="account-trigger-text">
                    <strong>{firstName}</strong>
                    <span>{roleLabel}</span>
                </span>
                <Icon name="chevronDown" />
            </button>
            {open && (
                <div className="account-panel" role="menu">
                    <div className="account-panel-header">
                        <strong>{user.name}</strong>
                        <span>{roleLabel}</span>
                    </div>
                    <div className="account-panel-divider" />
                    <button
                        type="button"
                        className="account-panel-logout"
                        role="menuitem"
                        disabled={loggingOut}
                        onClick={() => {
                            setOpen(false);
                            onLogout();
                        }}
                    >
                        <Icon name="logout" />
                        {loggingOut ? "Saindo…" : "Sair do sistema"}
                    </button>
                </div>
            )}
        </div>
    );
}

function DayDetails({ day }: { day: Availability }) {
    if (!day.is_active)
        return (
            <p className="detail-subtitle">
                Sala inativa. Novas reservas não estão disponíveis.
            </p>
        );
    const occupied = occupiedIntervals(day);
    return (
        <>
            <h3 className="interval-heading">Horários livres</h3>
            {day.free_intervals.length ? (
                day.free_intervals.map((interval) => (
                    <div className="detail-event" key={interval.start_at}>
                        <span className="event-line own-line" />
                        <strong>
                            {timeLabel(interval.start_at)} – {timeLabel(interval.end_at)}
                        </strong>
                    </div>
                ))
            ) : (
                <p className="detail-subtitle">Não há horários livres nesta data.</p>
            )}
            {occupied.length > 0 && (
                <>
                    <h3 className="interval-heading">Horários ocupados</h3>
                    {occupied.map((interval) => (
                        <div className="detail-event" key={interval.start_at}>
                            <span className="event-line" />
                            <strong>
                                {timeLabel(interval.start_at)} – {timeLabel(interval.end_at)}
                            </strong>
                        </div>
                    ))}
                </>
            )}
            <p className="availability-note">
                Consulta do dia inteiro, das 07h às 20h. Datas e horários passados
                também são exibidos.
            </p>
        </>
    );
}
