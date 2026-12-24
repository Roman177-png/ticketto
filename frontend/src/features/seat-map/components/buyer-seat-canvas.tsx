import { useCallback, useMemo, useRef, useState } from "react";

import type { SeatMapEntry } from "@/features/seat-map/lib/use-seat-map-socket";

interface Transform {
  x: number;
  y: number;
  scale: number;
}

const MIN_SCALE = 0.3;
const MAX_SCALE = 6;
const SEAT_RADIUS = 10;
const UNASSIGNED_FILL = "var(--color-border)";

function clampScale(scale: number): number {
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, scale));
}

function fillFor(seat: SeatMapEntry): string {
  if (seat.status === "sold" || seat.status === "blocked") return "var(--color-muted-foreground)";
  if (seat.status === "held") return "var(--color-muted-foreground)";
  return seat.price_tier_color ?? UNASSIGNED_FILL;
}

interface BuyerSeatCanvasProps {
  seats: SeatMapEntry[];
  selectedIds: Set<string>;
  onToggleSeat: (seat: SeatMapEntry) => void;
  onHoverSeat: (seat: SeatMapEntry | null, clientX: number, clientY: number) => void;
  className?: string;
}

export function BuyerSeatCanvas({
  seats,
  selectedIds,
  onToggleSeat,
  onHoverSeat,
  className,
}: BuyerSeatCanvasProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [transform, setTransform] = useState<Transform>({ x: 0, y: 0, scale: 1 });
  const panRef = useRef<{ startX: number; startY: number; start: Transform } | null>(null);
  const [isPanning, setIsPanning] = useState(false);

  const bounds = useMemo(() => {
    if (seats.length === 0) return { minX: 0, minY: 0, width: 400, height: 300 };
    const xs = seats.map((seat) => seat.x);
    const ys = seats.map((seat) => seat.y);
    const minX = Math.min(...xs) - 40;
    const minY = Math.min(...ys) - 40;
    return {
      minX,
      minY,
      width: Math.max(...xs) - minX + 40,
      height: Math.max(...ys) - minY + 40,
    };
  }, [seats]);

  const handleWheel = useCallback((event: React.WheelEvent<SVGSVGElement>) => {
    event.preventDefault();
    const rect = event.currentTarget.getBoundingClientRect();
    const screenX = event.clientX - rect.left;
    const screenY = event.clientY - rect.top;
    setTransform((current) => {
      const factor = Math.exp(-event.deltaY * 0.001);
      const nextScale = clampScale(current.scale * factor);
      const worldX = (screenX - current.x) / current.scale;
      const worldY = (screenY - current.y) / current.scale;
      return { scale: nextScale, x: screenX - worldX * nextScale, y: screenY - worldY * nextScale };
    });
  }, []);

  const handlePointerDown = useCallback(
    (event: React.PointerEvent<SVGSVGElement>) => {
      event.currentTarget.setPointerCapture(event.pointerId);
      panRef.current = { startX: event.clientX, startY: event.clientY, start: transform };
      setIsPanning(true);
    },
    [transform],
  );

  const handlePointerMove = useCallback((event: React.PointerEvent<SVGSVGElement>) => {
    if (!panRef.current) return;
    const { startX, startY, start } = panRef.current;
    setTransform({ x: start.x + (event.clientX - startX), y: start.y + (event.clientY - startY), scale: start.scale });
  }, []);

  const handlePointerUp = useCallback(() => {
    panRef.current = null;
    setIsPanning(false);
  }, []);

  return (
    <div className={className} style={{ touchAction: "none" }}>
      <svg
        ref={svgRef}
        width="100%"
        height="100%"
        viewBox={`${bounds.minX} ${bounds.minY} ${bounds.width} ${bounds.height}`}
        onWheel={handleWheel}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        role="img"
        aria-label="Seat map"
        style={{ cursor: isPanning ? "grabbing" : "grab" }}
      >
        <g transform={`translate(${transform.x} ${transform.y}) scale(${transform.scale})`}>
          {seats.map((seat) => {
            const selected = selectedIds.has(seat.seat_id);
            const clickable = seat.status === "available";
            return (
              <g
                key={seat.seat_id}
                data-seat-id={seat.seat_id}
                data-seat-status={seat.status}
                data-selected={selected}
                transform={`translate(${seat.x} ${seat.y})`}
                onPointerDown={(event) => event.stopPropagation()}
                onClick={() => clickable && onToggleSeat(seat)}
                onPointerEnter={(event) => onHoverSeat(seat, event.clientX, event.clientY)}
                onPointerLeave={() => onHoverSeat(null, 0, 0)}
                style={{ cursor: clickable ? "pointer" : "not-allowed" }}
              >
                <circle
                  r={SEAT_RADIUS}
                  fill={fillFor(seat)}
                  opacity={seat.status === "held" || seat.status === "sold" ? 0.35 : 1}
                  stroke={selected ? "var(--color-foreground)" : "transparent"}
                  strokeWidth={selected ? 3 : 0}
                />
                {selected && (
                  <circle r={SEAT_RADIUS + 4} fill="none" stroke="var(--color-primary)" strokeWidth={2} />
                )}
              </g>
            );
          })}
        </g>
      </svg>
    </div>
  );
}
