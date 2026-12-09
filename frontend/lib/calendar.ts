export type CalendarView = "month" | "week" | "day";

export function dateKey(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

export function addDays(date: Date, amount: number): Date {
  return new Date(
    date.getFullYear(),
    date.getMonth(),
    date.getDate() + amount,
    12,
  );
}

export function calendarDays(date: Date, view: CalendarView): Date[] {
  if (view === "day") return [date];
  const start =
    view === "month"
      ? new Date(date.getFullYear(), date.getMonth(), 1, 12)
      : date;
  const monday = addDays(start, -((start.getDay() + 6) % 7));
  const length =
    view === "week"
      ? 7
      : Math.ceil(
          (((start.getDay() + 6) % 7) +
            new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate()) /
            7,
        ) * 7;
  return Array.from({ length }, (_, index) => addDays(monday, index));
}

export function movePeriod(
  date: Date,
  view: CalendarView,
  direction: number,
): Date {
  if (view !== "month")
    return addDays(date, direction * (view === "week" ? 7 : 1));
  // Anchor to the first day so that January 31 never skips February.
  return new Date(date.getFullYear(), date.getMonth() + direction, 1, 12);
}
