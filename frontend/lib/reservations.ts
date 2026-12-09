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
