import { useEffect, useRef, useState } from "react";

import { useAuthStore } from "@/features/auth/stores/auth-store";

export type QueueStatusKind = "not_required" | "waiting" | "admitted";

export interface QueueStatusMessage {
  type: "waitingroom.status";
  status: QueueStatusKind;
  position: number | null;
  eta_seconds: number | null;
  access_token: string | null;
}

function wsUrl(eventId: string, token: string | null): string {
  const apiBase = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
  const wsBase = apiBase.replace(/^http/, "ws");
  const query = token ? `?token=${encodeURIComponent(token)}` : "";
  return `${wsBase}/ws/events/${eventId}/waiting-room/${query}`;
}

const MAX_BACKOFF_MS = 15_000;

export type ConnectionState = "connecting" | "open" | "reconnecting";

export function useWaitingRoomSocket(eventId: string) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [status, setStatus] = useState<QueueStatusMessage | null>(null);
  const [connectionState, setConnectionState] = useState<ConnectionState>("connecting");

  const attemptRef = useRef(0);
  const closedByUsRef = useRef(false);

  useEffect(() => {
    if (!accessToken) return undefined;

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
        setStatus(JSON.parse(event.data) as QueueStatusMessage);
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

  return { status, connectionState };
}
