export type Reservation = {
  id: number;
  room_id: number;
  user_id: number;
  start_at: string;
  end_at: string;
  status: "active" | "cancelled";
};
export type ReservationPage = {
  items: Reservation[];
  total: number;
  page: number;
  page_size: number;
};

export function reservationPayload(
  roomId: string,
  day: string,
  start: string,
  end: string,
) {
  return {
    room_id: Number(roomId),
    start_at: `${day}T${start}:00-03:00`,
    end_at: `${day}T${end}:00-03:00`,
  };
}

export const RESERVATION_RULES = {
  opening: "07:00",
  closing: "20:00",
  minMinutes: 30,
  maxMinutes: 240,
  maxActiveFuture: 3,
};

// Mirrors the documented rules for immediate feedback; the API still decides.
export function checkPeriod(
  day: string,
  start: string,
  end: string,
  now: number,
) {
  const { opening, closing, minMinutes, maxMinutes } = RESERVATION_RULES;
  const payload = reservationPayload("0", day, start, end);
  const startAt = Date.parse(payload.start_at);
  const endAt = Date.parse(payload.end_at);
  const result = (minutes: number | null, problem: string | null) => ({
    startAt,
    endAt,
    minutes,
    problem,
  });
  if (!day || !start || !end || Number.isNaN(startAt) || Number.isNaN(endAt))
    return result(null, "Preencha a data e os horários.");
  const minutes = (endAt - startAt) / 60000;
  if (minutes <= 0)
    return result(null, "O término deve ser depois do início.");
  if (minutes < minMinutes)
    return result(minutes, "A duração mínima é de 30 minutos.");
  if (minutes > maxMinutes)
    return result(minutes, "A duração máxima é de 4 horas.");
  // "HH:mm" strings sort in chronological order.
  if (start < opening || end > closing)
    return result(minutes, "Escolha horários entre 07h e 20h.");
  if (startAt < now)
    return result(minutes, "Esse horário já passou. Escolha um início futuro.");
  return result(minutes, null);
}

export function formatDuration(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (!hours) return `${rest}min`;
  return rest ? `${hours}h ${String(rest).padStart(2, "0")}min` : `${hours}h`;
}
