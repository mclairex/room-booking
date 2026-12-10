import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, apiGet } from "@/lib/api-client";
import type { Availability } from "@/lib/availability";

type Result = { key: string; data?: Availability; error?: string };

export function useDayAvailability(roomId: string, day: string) {
  const router = useRouter();
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState<Result>();
  const key = roomId && day ? `${roomId}:${day}:${version}` : "";

  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    apiGet<Availability>(
      `/api/rooms/${roomId}/availability?date=${day}`,
      controller.signal,
    )
      .then((data) => setResult({ key, data }))
      .catch((error) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          router.replace("/login");
          return;
        }
        setResult({
          key,
          error: "Não foi possível consultar a disponibilidade.",
        });
      });
    return () => controller.abort();
  }, [key, roomId, day, router]);

  // A result from another room or date is never shown as current.
  const current = result?.key === key ? result : undefined;
  return {
    data: current?.data,
    error: current?.error,
    loading: !!key && !current,
    refresh: () => setVersion((value) => value + 1),
  };
}
