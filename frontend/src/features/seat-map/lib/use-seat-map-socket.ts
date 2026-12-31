import { useEffect, useRef, useState } from "react";

import { useAuthStore } from "@/features/auth/stores/auth-store";

export type SeatStatus = "available" | "held" | "sold" | "blocked";

export interface SeatMapEntry {
  seat_id: string;
  x: number;
  y: number;
  label: string;
  row_name: string;
  section_name: string;
  status: SeatStatus;
  price_tier_id: string | null;
  price_tier_name: string | null;
  price_tier_color: string | null;
  price_amount: string | null;
  price_currency: string | null;
  service_fee_amount: string | null;
  total_price_amount: string | null;
}

type SnapshotMessage = { type: "seat.snapshot"; seats: SeatMapEntry[] };
type UpdateMessage = { type: "seat.update"; seats: { seat_id: string; status: SeatStatus }[] };

function wsUrl(eventId: string, token: string | null): string {
  const apiBase = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
  const wsBase = apiBase.replace(/^http/, "ws");
  const query = token ? `?token=${encodeURIComponent(token)}` : "";
  return `${wsBase}/ws/events/${eventId}/seats/${query}`;
}

const MAX_BACKOFF_MS = 15_000;

export type ConnectionState = "connecting" | "open" | "reconnecting";

export function useSeatMapSocket(eventId: string) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [seats, setSeats] = useState<Map<string, SeatMapEntry>>(new Map());
  const [connectionState, setConnectionState] = useState<ConnectionState>("connecting");

  const attemptRef = useRef(0);
  const closedByUsRef = useRef(false);

  useEffect(() => {
    closedByUsRef.current = false;
    let socket: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | undefined;

    const connect = () => {
      setConnectionState(attemptRef.current === 0 ? "connecting" : "reconnecting");
      socket = new WebSocket(wsUrl(eventId, accessToken));

      socket.onopen = () => {
        attemptRef.current = 0;
        setConnectionState("open");
      };

      socket.onmessage = (event) => {
        const message = JSON.parse(event.data) as SnapshotMessage | UpdateMessage;
        if (message.type === "seat.snapshot") {
          setSeats(new Map(message.seats.map((seat) => [seat.seat_id, seat])));
          return;
        }
        setSeats((current) => {
          const next = new Map(current);
          for (const { seat_id, status } of message.seats) {
            const existing = next.get(seat_id);
            if (existing) next.set(seat_id, { ...existing, status });
          }
          return next;
        });
      };

      socket.onclose = () => {
        if (closedByUsRef.current) return;
        const delay = Math.min(1000 * 2 ** attemptRef.current, MAX_BACKOFF_MS);
        attemptRef.current += 1;
        reconnectTimer = setTimeout(connect, delay);
      };
    };

    connect();

    return () => {
      closedByUsRef.current = true;
      clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, [eventId, accessToken]);

  return { seats, connectionState };
}
