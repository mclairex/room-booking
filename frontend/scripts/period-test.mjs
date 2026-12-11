// Pure functions behind the reservation modal. Node strips the TypeScript types.
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  occupiedIntervals,
  overlaps,
  statusAt,
} from "../lib/availability.ts";
import { checkPeriod, formatDuration } from "../lib/reservations.ts";

const day = "2030-01-02";
const now = Date.parse("2030-01-01T12:00:00-03:00");
const check = (start, end, at = now) => checkPeriod(day, start, end, at);

test("duração formatada", () => {
  assert.equal(formatDuration(45), "45min");
  assert.equal(formatDuration(60), "1h");
  assert.equal(formatDuration(65), "1h 05min");
  assert.equal(formatDuration(240), "4h");
});

test("limites de duração e expediente são inclusivos", () => {
  for (const [start, end] of [
    ["09:00", "09:30"],
    ["09:00", "13:00"],
    ["07:00", "08:00"],
    ["19:30", "20:00"],
  ])
    assert.equal(check(start, end).problem, null, `${start}-${end}`);
  assert.match(check("09:00", "09:29").problem, /mínima/);
  assert.match(check("09:00", "13:01").problem, /máxima/);
  assert.match(check("06:59", "08:00").problem, /entre 07h e 20h/);
  assert.match(check("19:00", "20:01").problem, /entre 07h e 20h/);
});

test("término igual ou anterior ao início não tem duração", () => {
  assert.equal(check("10:00", "10:00").minutes, null);
  assert.equal(check("10:00", "09:00").minutes, null);
});

test("campos vazios são inválidos", () => {
  assert.equal(check("", "10:00").minutes, null);
  assert.ok(checkPeriod("", "09:00", "10:00", now).problem);
});

test("horário passado usa o fuso UTC−3", () => {
  const at = Date.parse("2030-01-02T12:00:00Z"); // 09:00 em Teresina
  assert.equal(check("09:00", "10:00", at).problem, null);
  assert.match(check("08:59", "10:00", at).problem, /já passou/);
});

test("conflito considera sobreposição e permite intervalos adjacentes", () => {
  const occupied = occupiedIntervals({
    room_id: 1,
    date: day,
    timezone: "America/Fortaleza",
    is_active: true,
    // Livre fora de 10:00–11:00 (13:00Z–14:00Z).
    free_intervals: [
      { start_at: `${day}T10:00:00Z`, end_at: `${day}T13:00:00Z` },
      { start_at: `${day}T14:00:00Z`, end_at: `${day}T23:00:00Z` },
    ],
  });
  const conflicts = (start, end) => {
    const period = check(start, end);
    return overlaps(occupied, period.startAt, period.endAt);
  };
  assert.equal(conflicts("09:00", "10:00"), false);
  assert.equal(conflicts("11:00", "12:00"), false);
  assert.equal(conflicts("09:30", "10:30"), true);
  assert.equal(conflicts("10:15", "10:45"), true);
  assert.equal(conflicts("09:00", "12:00"), true);
});

test("fora do expediente a sala está fechada, não ocupada", () => {
  const data = {
    room_id: 1,
    date: day,
    timezone: "America/Fortaleza",
    is_active: true,
    // Ocupado apenas das 10:00 às 11:00 locais.
    free_intervals: [
      { start_at: `${day}T10:00:00Z`, end_at: `${day}T13:00:00Z` },
      { start_at: `${day}T14:00:00Z`, end_at: `${day}T23:00:00Z` },
    ],
  };
  const at = (time) => statusAt(data, Date.parse(`${day}T${time}:00-03:00`));
  assert.equal(at("06:59").kind, "closed");
  assert.equal(at("20:00").kind, "closed");
  assert.deepEqual(at("07:00"), { kind: "free", until: `${day}T13:00:00Z` });
  assert.deepEqual(at("10:00"), { kind: "busy", freeAt: `${day}T14:00:00Z` });
  assert.equal(at("11:00").kind, "free");
});
