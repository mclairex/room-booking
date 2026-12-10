export type RoomInput = {
  name: string;
  number: string | null;
  capacity: number;
  location: string;
};

export function roomPayload(data: FormData): RoomInput {
  const number = String(data.get("number") ?? "").trim();
  return {
    name: String(data.get("name")),
    number: number ? number : null,
    capacity: Number(data.get("capacity")),
    location: String(data.get("location")),
  };
}
