import {
  occupiedIntervals,
  timeLabel,
  type Availability,
} from "@/lib/availability";
import { RESERVATION_RULES, reservationPayload } from "@/lib/reservations";

// Compact read-only view of a day. The reservation modal keeps its own
// timeline, which also draws the period being selected.
export function DayBar({ data }: { data: Availability }) {
  const business = reservationPayload(
    "0",
    data.date,
    RESERVATION_RULES.opening,
    RESERVATION_RULES.closing,
  );
  const opening = Date.parse(business.start_at);
  const length = Date.parse(business.end_at) - opening;
  const percent = (value: string) =>
    Math.min(100, Math.max(0, ((Date.parse(value) - opening) / length) * 100));
  const occupied = occupiedIntervals(data);
  const summary = occupied.length
    ? `Ocupado: ${occupied
        .map((item) => `${timeLabel(item.start_at)}–${timeLabel(item.end_at)}`)
        .join(", ")}`
    : "Dia inteiro livre";

  return (
    <div role="img" aria-label={summary} title={summary}>
      <div className="day-bar-track">
        {occupied.map((item) => (
          <span
            key={item.start_at}
            style={{
              left: `${percent(item.start_at)}%`,
              width: `${percent(item.end_at) - percent(item.start_at)}%`,
            }}
          />
        ))}
      </div>
      <div className="day-bar-hours" aria-hidden="true">
        <span>07h</span>
        <span>13h30</span>
        <span>20h</span>
      </div>
    </div>
  );
}
