"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api-client";
import { BUSINESS_TIMEZONE, timeLabel, type Room } from "@/lib/availability";
import type { Reservation, ReservationPage } from "@/lib/reservations";
import { Icon } from "@/components/ui/icon";

const PAGE_SIZE = 100; // Maximum accepted by the API.

export const shortDate = (value: string) =>
  new Intl.DateTimeFormat("pt-BR", {
    timeZone: BUSINESS_TIMEZONE,
    day: "2-digit",
    month: "2-digit",
  }).format(new Date(value));

type Upcoming = { items?: Reservation[]; error?: boolean };

// Uses only the existing listing, which is ordered by start time. Admins may
// filter by date; other users cannot, so we read the last page, where their
// future reservations are (at most three can be active).
async function loadUpcoming(
  isAdmin: boolean,
  today: string,
  signal: AbortSignal,
) {
  const query = `/api/reservations?page_size=${PAGE_SIZE}${isAdmin ? `&date_from=${today}` : ""}`;
  let page = await apiGet<ReservationPage>(`${query}&page=1`, signal);
  if (!isAdmin && page.total > PAGE_SIZE)
    page = await apiGet<ReservationPage>(
      `${query}&page=${Math.ceil(page.total / PAGE_SIZE)}`,
      signal,
    );
  return page.items;
}

export function useUpcomingReservations({
  enabled,
  isAdmin,
  today,
  now,
  version,
}: {
  enabled: boolean;
  isAdmin: boolean;
  today: string;
  now: number;
  version: number;
}): Upcoming {
  const [result, setResult] = useState<Upcoming & { version: number }>();

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    loadUpcoming(isAdmin, today, controller.signal)
      .then((items) => setResult({ version, items }))
      .catch(() => {
        if (!controller.signal.aborted) setResult({ version, error: true });
      });
    return () => controller.abort();
  }, [enabled, isAdmin, today, version]);

  if (result?.version !== version) return {};
  return {
    error: result.error,
    items: result.items
      ?.filter(
        (item) => item.status === "active" && Date.parse(item.end_at) > now,
      )
      .slice(0, 3),
  };
}

export function UpcomingList({
  upcoming,
  rooms,
  title,
}: {
  upcoming: Upcoming;
  rooms: Room[];
  title: string;
}) {
  return (
    <section className="card detail-card">
      <h2>{title}</h2>
      {upcoming.error ? (
        <p className="detail-subtitle" role="alert">
          Não foi possível carregar as próximas reservas.
        </p>
      ) : !upcoming.items ? (
        <p className="detail-subtitle" role="status">
          Consultando…
        </p>
      ) : !upcoming.items.length ? (
        <p className="detail-subtitle">Nenhuma reserva futura.</p>
      ) : (
        <ul className="upcoming-list">
          {upcoming.items.map((item) => (
            <li key={item.id}>
              <div>
                <strong>
                  {shortDate(item.start_at)} · {timeLabel(item.start_at)}–
                  {timeLabel(item.end_at)}
                </strong>
                <span>
                  {rooms.find((room) => room.id === item.room_id)?.name ??
                    `Sala #${item.room_id}`}
                </span>
              </div>
              <span className="badge badge-warning">
                <Icon name="clock" />
                Marcada
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
