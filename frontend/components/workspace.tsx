"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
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
    statusAt,
    timeLabel,
    type Availability,
    type Room,
} from "@/lib/availability";
import { ApiError, apiGet } from "@/lib/api-client";
import { ReservationForm } from "@/components/reservation-form";
import { ReservationList } from "@/components/reservation-list";
import { DeactivateRoomDialog, RoomForm } from "@/components/room-admin";
import { AdminPanel } from "@/components/admin-panel";
import { Onboarding } from "@/components/onboarding";
import { Icon } from "@/components/ui/icon";
import { DayBar } from "@/components/day-bar";
import { RoomList } from "@/components/room-list";
import {
    shortDate,
    UpcomingList,
    useUpcomingReservations,
} from "@/components/upcoming-reservations";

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
    const [section, setSection] = useState<
        "agenda" | "rooms" | "reservations" | "admin"
    >("agenda");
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
    const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
    const [tourActive, setTourActive] = useState(false);
    const endTour = useCallback(() => setTourActive(false), []);

    // Os elementos apresentados ficam na agenda, por isso voltamos a ela.
    function startTour() {
        setSection("agenda");
        setTourActive(true);
    }

    useEffect(() => {
        setSidebarCollapsed(localStorage.getItem("sidebar-collapsed") === "1");
    }, []);

    function toggleSidebar() {
        setSidebarCollapsed((value) => {
            const next = !value;
            localStorage.setItem("sidebar-collapsed", next ? "1" : "0");
            return next;
        });
    }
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
    const isAdmin = user.role === "admin";
    const upcoming = useUpcomingReservations({
        enabled: section === "agenda",
        isAdmin,
        today: todayKey,
        now: nowTs,
        version: retry,
    });
    const title =
        section === "agenda"
            ? "Agenda"
            : section === "rooms"
                ? "Salas"
                : section === "admin"
                    ? "Painel de Controle"
                    : isAdmin
                        ? "Reservas"
                        : "Minhas reservas";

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
        // Free days stay blank so that days with reservations stand out.
        if (!data || status.kind === "free") return null;
        const occupied = occupiedIntervals(data);
        return (
            <span className="calendar-event">
                <b>
                    {data.free_intervals.length
                        ? `${timeLabel(occupied[0].start_at)}–${timeLabel(occupied[0].end_at)}`
                        : "Lotado"}
                </b>
                {data.free_intervals.length > 0 && occupied.length > 1 && (
                    <span>+{occupied.length - 1}</span>
                )}
            </span>
        );
    }

    return (
        <div className={`workspace ${sidebarCollapsed ? "sidebar-collapsed" : ""}`}>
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
                    <span className="nav-label">
                        sala<span className="brand-light">livre</span>
                        <span className="brand-period">.</span>
                    </span>
                </Link>
                <nav aria-label="Navegação principal">
                    <span className="nav-section-label nav-label">Principal</span>
                    {(
                        [
                            ["agenda", "calendar", "Agenda"],
                            ["rooms", "room", "Salas"],
                            [
                                "reservations",
                                "list",
                                isAdmin ? "Reservas" : "Minhas reservas",
                            ],
                        ] as const
                    ).map(([id, icon, label]) => (
                        <button
                            key={id}
                            type="button"
                            data-tour={`nav-${id}`}
                            aria-current={section === id ? "page" : undefined}
                            title={sidebarCollapsed ? label : undefined}
                            onClick={() => setSection(id)}
                        >
                            <Icon name={icon} />
                            <span className="nav-label">{label}</span>
                        </button>
                    ))}
                    {isAdmin && (
                        <>
                            <span className="nav-section-label nav-label">
                                Administração
                            </span>
                            <button
                                type="button"
                                data-tour="nav-admin"
                                aria-current={section === "admin" ? "page" : undefined}
                                title={sidebarCollapsed ? "Painel de Controle" : undefined}
                                onClick={() => setSection("admin")}
                            >
                                <Icon name="lock" />
                                <span className="nav-label">Painel de Controle</span>
                            </button>
                        </>
                    )}
                </nav>
            </aside>
            <main className="workspace-main">
                <div className="workspace-topline">
                    <button
                        type="button"
                        className="btn btn-outline btn-icon sidebar-toggle"
                        aria-label={sidebarCollapsed ? "Expandir menu" : "Recolher menu"}
                        title={sidebarCollapsed ? "Expandir menu" : "Recolher menu"}
                        onClick={toggleSidebar}
                    >
                        <Icon name="sidebar" />
                    </button>
                    <AccountMenu
                        user={user}
                        loggingOut={loggingOut}
                        onLogout={logout}
                        onStartTour={startTour}
                    />
                </div>
                {logoutError && <p role="alert">{logoutError}</p>}
                <header className="workspace-heading">
                    <h1>{title}</h1>
                    <div className="workspace-header-actions">
                        {section !== "admin" && (
                            <button
                                type="button"
                                className="btn btn-outline btn-icon"
                                aria-label="Atualizar dados"
                                title="Atualizar dados"
                                onClick={refresh}
                                disabled={roomsLoading}
                            >
                                <Icon name="refresh" />
                            </button>
                        )}
                        {section !== "admin" && (
                            <button
                                type="button"
                                data-tour="new-reservation"
                                className={`btn ${section === "rooms" && isAdmin ? "btn-outline" : "btn-primary"}`}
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
                                <Icon name="calendarPlus" />
                                Nova reserva
                            </button>
                        )}
                        {section === "rooms" && isAdmin && (
                            <button
                                type="button"
                                className="btn btn-primary"
                                disabled={roomsLoading}
                                onClick={() => {
                                    setNotice("");
                                    setRoomEditor("new");
                                }}
                            >
                                <Icon name="plus" />
                                Nova sala
                            </button>
                        )}
                    </div>
                </header>
                {notice && (
                    <p className="preview-message page-notice" role="status">
                        {notice}
                    </p>
                )}
                {section === "admin" ? (
                    <AdminPanel currentUserId={user.id} />
                ) : section === "reservations" ? (
                    <ReservationList
                        user={user}
                        rooms={rooms}
                        version={retry}
                        onChanged={refresh}
                    />
                ) : roomsLoading ? (
                    <p className="card workspace-state" role="status">
                        Carregando salas…
                    </p>
                ) : roomsError ? (
                    <div className="card workspace-state" role="alert">
                        <p>{roomsError}</p>
                        <button className="btn btn-outline" type="button" onClick={refresh}>
                            Tentar novamente
                        </button>
                    </div>
                ) : !rooms.length ? (
                    <section className="card workspace-state">
                        <h2>Ainda não há salas cadastradas.</h2>
                        <p>
                            As salas aparecerão aqui quando forem cadastradas por um
                            administrador.
                        </p>
                    </section>
                ) : section === "rooms" ? (
                    <RoomList
                        rooms={rooms}
                        today={todayKey}
                        now={nowTs}
                        version={retry}
                        isAdmin={isAdmin}
                        onOpenAgenda={(item) => {
                            setRoomId(String(item.id));
                            setSection("agenda");
                        }}
                        onEdit={(item) => {
                            setNotice("");
                            setRoomEditor(item);
                        }}
                        onDeactivate={(item) => {
                            setNotice("");
                            setDeactivatingRoom(item);
                        }}
                    />
                ) : (
                    room && (
                        <>
                            <section className="room-toolbar" aria-label="Sala selecionada">
                                <label>
                                    Sala
                                    <select
                                        className="control"
                                        value={roomId}
                                        onChange={(event) => setRoomId(event.target.value)}
                                    >
                                        {rooms.map((item) => (
                                            <option value={item.id} key={item.id}>
                                                {item.name}
                                            </option>
                                        ))}
                                    </select>
                                </label>
                                <span className="cell-meta">
                                    <Icon name="users" />
                                    {room.capacity} pessoas
                                </span>
                                <span className="cell-meta">
                                    <Icon name="mapPin" />
                                    {room.location}
                                    {room.number ? ` · Nº ${room.number}` : ""}
                                </span>
                                <span
                                    className={`badge ${room.is_active ? "badge-success" : "badge-neutral"}`}
                                >
                                    <Icon name={room.is_active ? "check" : "unavailable"} />
                                    {room.is_active ? "Sala ativa" : "Sala inativa"}
                                </span>
                            </section>
                            <section className="card summary-strip" aria-label="Resumo">
                                <NowSummary result={todayResult} now={nowTs} />
                                <TodaySummary result={todayResult} />
                                <div>
                                    <h2>{isAdmin ? "Próxima reserva" : "Sua próxima reserva"}</h2>
                                    {upcoming.error ? (
                                        <p className="summary-value">Indisponível</p>
                                    ) : !upcoming.items ? (
                                        <p className="summary-value">Consultando…</p>
                                    ) : upcoming.items[0] ? (
                                        <>
                                            <p className="summary-value is-warning">
                                                {shortDate(upcoming.items[0].start_at)} ·{" "}
                                                {timeLabel(upcoming.items[0].start_at)}
                                            </p>
                                            <p>
                                                {rooms.find(
                                                    (item) => item.id === upcoming.items?.[0]?.room_id,
                                                )?.name}
                                            </p>
                                        </>
                                    ) : (
                                        <p className="summary-value">Nenhuma</p>
                                    )}
                                </div>
                            </section>
                            <div className="agenda-layout">
                                <section
                                    className="card calendar-card"
                                    data-tour="calendar"
                                    aria-label="Calendário da sala"
                                >
                                    <div className="calendar-toolbar">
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
                                                                [
                                                                    ...value.data.free_intervals.map(
                                                                        (item) => ({ ...item, busy: false }),
                                                                    ),
                                                                    ...occupiedIntervals(value.data).map(
                                                                        (item) => ({ ...item, busy: true }),
                                                                    ),
                                                                ]
                                                                    .sort(
                                                                        (a, b) =>
                                                                            Date.parse(a.start_at) -
                                                                            Date.parse(b.start_at),
                                                                    )
                                                                    .map((interval) => (
                                                                        <div
                                                                            className={`schedule-event ${interval.busy ? "is-busy" : ""}`}
                                                                            key={interval.start_at}
                                                                        >
                                                                            <strong>
                                                                                {timeLabel(interval.start_at)} –{" "}
                                                                                {timeLabel(interval.end_at)}
                                                                            </strong>
                                                                            <span>
                                                                                {interval.busy ? "Ocupado" : "Livre"}
                                                                            </span>
                                                                        </div>
                                                                    ))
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
                                            <i className="legend-busy" />
                                            Horário ocupado
                                        </span>
                                        <span>
                                            <i className="legend-free" />
                                            Sem marcação: dia livre
                                        </span>
                                        <small>
                                            Horários de Teresina (UTC−3) · A consulta não garante
                                            a reserva.
                                        </small>
                                    </div>
                                </section>
                                <aside className="agenda-details">
                                    <section className="card detail-card">
                                        <h2 className="detail-date">
                                            {selected.toLocaleDateString("pt-BR", {
                                                weekday: "long",
                                                day: "numeric",
                                                month: "long",
                                            })}
                                        </h2>
                                        <p className="detail-subtitle">{room.name}</p>
                                        {!selectedResult ? (
                                            <p role="status">Consultando horários…</p>
                                        ) : selectedResult.error ? (
                                            <div role="alert">
                                                <p>{selectedResult.error}</p>
                                                <button
                                                    type="button"
                                                    className="btn btn-outline"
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
                                            className="btn btn-outline detail-action"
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
                                    <UpcomingList
                                        upcoming={upcoming}
                                        rooms={rooms}
                                        title={isAdmin ? "Próximas reservas" : "Suas próximas reservas"}
                                    />
                                </aside>
                            </div>
                        </>
                    )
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
                <Onboarding
                    user={user}
                    active={tourActive}
                    ready={section === "agenda" && !roomsLoading}
                    onStart={startTour}
                    onEnd={endTour}
                />
            </main>
        </div>
    );
}

function AccountMenu({
    user,
    loggingOut,
    onLogout,
    onStartTour,
}: {
    user: User;
    loggingOut: boolean;
    onLogout: () => void;
    onStartTour: () => void;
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
                        role="menuitem"
                        onClick={() => {
                            setOpen(false);
                            onStartTour();
                        }}
                    >
                        <Icon name="help" />
                        Tour pelo sistema
                    </button>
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

function NowSummary({ result, now }: { result?: DayResult; now: number }) {
    let value = "Consultando…";
    let note = "";
    let tone = "";
    if (result?.error) value = "Indisponível";
    else if (result?.data && !result.data.is_active) {
        value = "Sala inativa";
        note = "Não aceita novas reservas";
    } else if (result?.data) {
        const status = statusAt(result.data, now);
        if (status.kind === "free") {
            value = "Livre";
            note = `até as ${timeLabel(status.until)}`;
            tone = "is-success";
        } else if (status.kind === "busy") {
            value = "Ocupada";
            note = status.freeAt
                ? `livre a partir das ${timeLabel(status.freeAt)}`
                : "sem horários livres até o fechamento";
            tone = "is-warning";
        } else {
            value = "Fora do horário";
            note = "Funcionamento das 07h às 20h";
        }
    }
    return (
        <div>
            <h2>Agora</h2>
            <p className={`summary-value ${tone}`}>{value}</p>
            <p>{note}</p>
        </div>
    );
}

function TodaySummary({ result }: { result?: DayResult }) {
    const occupied = result?.data ? occupiedIntervals(result.data) : [];
    return (
        <div>
            <h2>Ocupação hoje</h2>
            <p className="summary-value">
                {result?.error
                    ? "Indisponível"
                    : !result?.data
                        ? "Consultando…"
                        : !result.data.is_active
                            ? "—"
                            : occupied.length
                                ? `${timeLabel(occupied[0].start_at)}–${timeLabel(occupied[0].end_at)}`
                                : "Nenhuma reserva"}
            </p>
            <p>
                {occupied.length > 1
                    ? `e mais ${occupied.length - 1} período${occupied.length > 2 ? "s" : ""}`
                    : ""}
            </p>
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
            <DayBar data={day} />
            <h3 className="interval-heading">Horários livres</h3>
            {day.free_intervals.length ? (
                day.free_intervals.map((interval) => (
                    <div className="detail-event is-free" key={interval.start_at}>
                        {timeLabel(interval.start_at)} – {timeLabel(interval.end_at)}
                    </div>
                ))
            ) : (
                <p className="detail-subtitle">Não há horários livres nesta data.</p>
            )}
            {occupied.length > 0 && (
                <>
                    <h3 className="interval-heading">Horários ocupados</h3>
                    {occupied.map((interval) => (
                        <div className="detail-event is-busy" key={interval.start_at}>
                            {timeLabel(interval.start_at)} – {timeLabel(interval.end_at)}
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
