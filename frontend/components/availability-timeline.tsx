import {
  occupiedIntervals,
  timeLabel,
  type Availability,
} from "@/lib/availability";
import { RESERVATION_RULES, reservationPayload } from "@/lib/reservations";

const HOUR_MARKS = [7, 10, 13, 16, 20];

export function AvailabilityTimeline({
  day,
  data,
  loading,
  error,
  selection,
  onRefresh,
}: {
  day: string;
  data?: Availability;
  loading: boolean;
  error?: string;
  selection: { startAt: number; endAt: number } | null;
  onRefresh: () => void;
}) {
  return (
    <section className="timeline" aria-labelledby="timeline-title">
      <div className="timeline-heading">
        <h3 id="timeline-title">Disponibilidade do dia</h3>
        <button type="button" disabled={loading || !day} onClick={onRefresh}>
          {error ? "Tentar novamente" : "Atualizar"}
        </button>
      </div>
      {!day ? (
        <p className="timeline-message">Informe uma data para consultar.</p>
      ) : loading ? (
        <p className="timeline-message" role="status">
          Consultando horários…
        </p>
      ) : error || !data ? (
        <p className="timeline-message" role="alert">
          {error}
        </p>
      ) : !data.is_active ? (
        <p className="timeline-message" role="alert">
          Esta sala está inativa e não aceita novas reservas.
        </p>
      ) : (
        <TimelineBar data={data} selection={selection} />
      )}
    </section>
  );
}

function TimelineBar({
  data,
  selection,
}: {
  data: Availability;
  selection: { startAt: number; endAt: number } | null;
}) {
  const window = reservationPayload(
    "0",
    data.date,
    RESERVATION_RULES.opening,
    RESERVATION_RULES.closing,
  );
  const opening = Date.parse(window.start_at);
  const length = Date.parse(window.end_at) - opening;
  const percent = (value: number) =>
    Math.min(100, Math.max(0, ((value - opening) / length) * 100));
  const span = (startAt: number, endAt: number) => ({
    left: `${percent(startAt)}%`,
    width: `${percent(endAt) - percent(startAt)}%`,
  });
  const occupied = occupiedIntervals(data);
  const summary = occupied.length
    ? `Ocupado: ${occupied
        .map(
          (item) => `${timeLabel(item.start_at)}–${timeLabel(item.end_at)}`,
        )
        .join(", ")}.`
    : "Nenhuma reserva neste dia.";

  return (
    <>
      {/* The summary below carries the same information as text. */}
      <div aria-hidden="true">
        <div className="timeline-track">
          {occupied.map((item) => (
            <span
              key={item.start_at}
              className="timeline-busy"
              style={span(
                Date.parse(item.start_at),
                Date.parse(item.end_at),
              )}
            />
          ))}
          {selection && (
            <span
              className="timeline-selection"
              style={span(selection.startAt, selection.endAt)}
            />
          )}
        </div>
        <div className="timeline-hours">
          {HOUR_MARKS.map((hour) => (
            <span
              key={hour}
              style={{
                left: `${percent(opening + (hour - HOUR_MARKS[0]) * 3600000)}%`,
              }}
            >
              {String(hour).padStart(2, "0")}h
            </span>
          ))}
        </div>
      </div>
      <p className="timeline-summary">{summary}</p>
      <ul className="timeline-legend" aria-label="Legenda">
        <li>
          <i className="legend-free-slot" />
          Disponível
        </li>
        <li>
          <i className="legend-busy-slot" />
          Ocupado
        </li>
        <li>
          <i className="legend-selection" />
          Seu horário
        </li>
      </ul>
    </>
  );
}
