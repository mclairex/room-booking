"use client";

import { useState } from "react";
import { statusAt, timeLabel, type Room } from "@/lib/availability";
import { useDayAvailability } from "@/lib/use-day-availability";
import { DayBar } from "@/components/day-bar";
import { Icon } from "@/components/ui/icon";

type Actions = {
  isAdmin: boolean;
  onOpenAgenda: (room: Room) => void;
  onEdit: (room: Room) => void;
  onDeactivate: (room: Room) => void;
};

export function RoomList({
  rooms,
  today,
  now,
  version,
  ...actions
}: Actions & {
  rooms: Room[];
  today: string;
  now: number;
  version: number;
}) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const term = search.trim().toLocaleLowerCase("pt-BR");
  const visible = rooms.filter(
    (room) =>
      (status === "all" || room.is_active === (status === "active")) &&
      `${room.name} ${room.location} ${room.number ?? ""}`
        .toLocaleLowerCase("pt-BR")
        .includes(term),
  );

  return (
    <>
      <div className="filters">
        <input
          type="search"
          className="control room-search"
          aria-label="Buscar sala"
          placeholder="Buscar por nome ou local"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <select
          className="control room-status-filter"
          aria-label="Filtrar por cadastro"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
        >
          <option value="all">Todas</option>
          <option value="active">Ativas</option>
          <option value="inactive">Inativas</option>
        </select>
      </div>
      {visible.length ? (
        <div className="card table-card">
          <table className="data-table room-table">
            <caption className="sr-note">Salas cadastradas</caption>
            <thead>
              <tr>
                <th scope="col">Sala</th>
                <th scope="col">Lugares</th>
                <th scope="col">Disponibilidade hoje</th>
                <th scope="col">Cadastro</th>
                <th scope="col" className="cell-actions">
                  Ações
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((room) => (
                // The key remounts the row on refresh, discarding old results.
                <RoomRow
                  key={`${room.id}:${room.is_active}:${version}`}
                  room={room}
                  today={today}
                  now={now}
                  {...actions}
                />
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="card empty-state">
          <p>Nenhuma sala corresponde à busca.</p>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => {
              setSearch("");
              setStatus("all");
            }}
          >
            Limpar filtros
          </button>
        </div>
      )}
    </>
  );
}

function RoomRow({
  room,
  today,
  now,
  isAdmin,
  onOpenAgenda,
  onEdit,
  onDeactivate,
}: Actions & { room: Room; today: string; now: number }) {
  return (
    <tr className={room.is_active ? undefined : "row-muted"}>
      <td className="cell-main">
        <strong>{room.name}</strong>
        <span className="cell-meta">
          <Icon name="mapPin" />
          {room.location}
          {room.number ? ` · Nº ${room.number}` : ""}
        </span>
      </td>
      <td data-label="Lugares">
        <span className="cell-meta">
          <Icon name="users" />
          {room.capacity}
        </span>
      </td>
      <td data-label="Disponibilidade hoje" className="cell-availability">
        {room.is_active ? (
          <RoomToday roomId={String(room.id)} today={today} now={now} />
        ) : (
          <span className="cell-note">Não aceita novas reservas</span>
        )}
      </td>
      <td data-label="Cadastro">
        {room.is_active ? (
          <span className="badge badge-success">
            <Icon name="check" />
            Ativa
          </span>
        ) : (
          <span className="badge badge-neutral">
            <Icon name="unavailable" />
            Inativa
          </span>
        )}
      </td>
      <td className="cell-actions">
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={() => onOpenAgenda(room)}
          >
            Ver agenda
          </button>
          {isAdmin && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => onEdit(room)}
            >
              Editar
            </button>
          )}
          {isAdmin && room.is_active && (
            <button
              type="button"
              className="btn btn-danger-ghost btn-sm"
              onClick={() => onDeactivate(room)}
            >
              Desativar
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}

function RoomToday({
  roomId,
  today,
  now,
}: {
  roomId: string;
  today: string;
  now: number;
}) {
  const { data, error } = useDayAvailability(roomId, today);
  if (error) return <span className="cell-note">Não foi possível consultar</span>;
  if (!data) return <span className="cell-note">Consultando…</span>;
  if (!data.is_active)
    return <span className="cell-note">Não aceita novas reservas</span>;

  const status = statusAt(data, now);
  return (
    <>
      <span className={`now-label now-${status.kind}`}>
        {status.kind === "free"
          ? `Livre até ${timeLabel(status.until)}`
          : status.kind === "busy"
            ? "Ocupada agora"
            : "Fora do horário"}
      </span>
      <DayBar data={data} />
    </>
  );
}
