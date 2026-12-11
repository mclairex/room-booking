export type Room = {
  id: number;
  name: string;
  number: string | null;
  capacity: number;
  location: string;
  is_active: boolean;
};
export type Interval = { start_at: string; end_at: string };
export type Availability = {
  room_id: number;
  date: string;
  timezone: string;
  is_active: boolean;
  free_intervals: Interval[];
};
export const BUSINESS_TIMEZONE = "America/Fortaleza";

export function timeLabel(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    timeZone: BUSINESS_TIMEZONE,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(new Date(value));
}

// The public API exposes free periods, never identities or private reservations.
// Fortaleza uses UTC-3 for the documented 07:00–20:00 business window.
export function occupiedIntervals(day: Availability): Interval[] {
  if (!day.is_active) return [];
  const end = Date.parse(`${day.date}T20:00:00-03:00`);
  let cursor = Date.parse(`${day.date}T07:00:00-03:00`);
  const result: Interval[] = [];
  for (const free of [...day.free_intervals].sort(
    (a, b) => Date.parse(a.start_at) - Date.parse(b.start_at),
  )) {
    const start = Date.parse(free.start_at);
    if (start > cursor)
      result.push({
        start_at: new Date(cursor).toISOString(),
        end_at: new Date(start).toISOString(),
      });
    cursor = Math.max(cursor, Date.parse(free.end_at));
  }
  if (cursor < end)
    result.push({
      start_at: new Date(cursor).toISOString(),
      end_at: new Date(end).toISOString(),
    });
  return result;
}

export type NowStatus =
  | { kind: "free"; until: string }
  | { kind: "busy"; freeAt?: string }
  | { kind: "closed" };

// Outside 07:00–20:00 the room is closed, which is not the same as occupied.
export function statusAt(day: Availability, now: number): NowStatus {
  const opening = Date.parse(`${day.date}T07:00:00-03:00`);
  const closing = Date.parse(`${day.date}T20:00:00-03:00`);
  if (now < opening || now >= closing) return { kind: "closed" };
  const next = [...day.free_intervals]
    .sort((a, b) => Date.parse(a.start_at) - Date.parse(b.start_at))
    .find((interval) => Date.parse(interval.end_at) > now);
  if (next && Date.parse(next.start_at) <= now)
    return { kind: "free", until: next.end_at };
  return { kind: "busy", freeAt: next?.start_at };
}

// Half-open intervals: back-to-back reservations do not conflict.
export function overlaps(
  intervals: Interval[],
  startAt: number,
  endAt: number,
): boolean {
  return intervals.some(
    (item) =>
      startAt < Date.parse(item.end_at) && endAt > Date.parse(item.start_at),
  );
}
