import { useEffect, useState } from "react";

function remaining(expiresAt: string): number {
  return Math.max(0, Math.floor((new Date(expiresAt).getTime() - Date.now()) / 1000));
}

export function HoldTimer({ expiresAt, onExpire }: { expiresAt: string; onExpire: () => void }) {
  const [seconds, setSeconds] = useState(() => remaining(expiresAt));

  useEffect(() => {
    const interval = setInterval(() => {
      const next = remaining(expiresAt);
      setSeconds(next);
      if (next <= 0) onExpire();
    }, 1000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expiresAt]);

  const minutes = Math.floor(seconds / 60);
  const secs = seconds % 60;
  const low = seconds <= 60;

  return (
    <span
      className={`font-display text-lg font-semibold tabular-nums ${low ? "text-destructive" : ""}`}
    >
      {minutes}:{secs.toString().padStart(2, "0")}
    </span>
  );
}
