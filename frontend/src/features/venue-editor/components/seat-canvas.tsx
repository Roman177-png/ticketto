import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { type CanvasSeat, SeatNode } from "@/features/venue-editor/components/seat-node";

export type CanvasTool = "select" | "pan";

interface Transform {
  x: number;
  y: number;
  scale: number;
}

type DragState =
  | { kind: "none" }
  | { kind: "pan"; startClientX: number; startClientY: number; startTransform: Transform }
  | { kind: "marquee"; startWorld: { x: number; y: number }; currentWorld: { x: number; y: number } }
  | {
      kind: "move";
      pointerId: number;
      seatIds: string[];
      startWorld: { x: number; y: number };
      offset: { dx: number; dy: number };
    };

interface SeatCanvasProps {
  seats: CanvasSeat[];
  selectedIds: Set<string>;
  onSelectionChange: (ids: Set<string>) => void;
  onSeatsMove?: (seatIds: string[], dx: number, dy: number) => void;
  tool?: CanvasTool;
  seatRadius?: number;
  className?: string;
}

const MIN_SCALE = 0.1;
const MAX_SCALE = 6;
const CULL_MARGIN = 60;

function clampScale(scale: number): number {
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, scale));
}

export function SeatCanvas({
  seats,
  selectedIds,
  onSelectionChange,
  onSeatsMove,
  tool = "select",
  seatRadius = 10,
  className,
}: SeatCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const [size, setSize] = useState({ width: 800, height: 600 });
  const [transform, setTransform] = useState<Transform>({ x: 0, y: 0, scale: 1 });
  const [drag, setDrag] = useState<DragState>({ kind: "none" });

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (entry) {
        setSize({ width: entry.contentRect.width, height: entry.contentRect.height });
      }
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const toWorld = useCallback(
    (clientX: number, clientY: number) => {
      const rect = svgRef.current?.getBoundingClientRect();
      const screenX = clientX - (rect?.left ?? 0);
      const screenY = clientY - (rect?.top ?? 0);
      return {
        x: (screenX - transform.x) / transform.scale,
        y: (screenY - transform.y) / transform.scale,
      };
    },
    [transform],
  );

  const visibleSeats = useMemo(() => {
    const worldLeft = -transform.x / transform.scale - CULL_MARGIN;
    const worldTop = -transform.y / transform.scale - CULL_MARGIN;
    const worldRight = (size.width - transform.x) / transform.scale + CULL_MARGIN;
    const worldBottom = (size.height - transform.y) / transform.scale + CULL_MARGIN;
    return seats.filter(
      (seat) =>
        seat.x >= worldLeft && seat.x <= worldRight && seat.y >= worldTop && seat.y <= worldBottom,
    );
  }, [seats, transform, size]);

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
      return {
        scale: nextScale,
        x: screenX - worldX * nextScale,
        y: screenY - worldY * nextScale,
      };
    });
  }, []);

  const handleBackgroundPointerDown = useCallback(
    (event: React.PointerEvent<SVGSVGElement>) => {
      event.currentTarget.setPointerCapture(event.pointerId);
      if (tool === "pan") {
        setDrag({
          kind: "pan",
          startClientX: event.clientX,
          startClientY: event.clientY,
          startTransform: transform,
        });
        return;
      }
      const world = toWorld(event.clientX, event.clientY);
      setDrag({ kind: "marquee", startWorld: world, currentWorld: world });
    },
    [tool, transform, toWorld],
  );

  const handleSeatPointerDown = useCallback(
    (event: React.PointerEvent, seat: CanvasSeat) => {
      event.stopPropagation();
      if (tool !== "select") return;

      const additive = event.shiftKey || event.metaKey || event.ctrlKey;
      let nextSelection: Set<string>;
      if (additive) {
        nextSelection = new Set(selectedIds);
        if (nextSelection.has(seat.id)) nextSelection.delete(seat.id);
        else nextSelection.add(seat.id);
      } else if (selectedIds.has(seat.id)) {
        nextSelection = selectedIds;
      } else {
        nextSelection = new Set([seat.id]);
      }
      onSelectionChange(nextSelection);

      if (!onSeatsMove) return;
      event.currentTarget.setPointerCapture(event.pointerId);
      const world = toWorld(event.clientX, event.clientY);
      setDrag({
        kind: "move",
        pointerId: event.pointerId,
        seatIds: [...nextSelection],
        startWorld: world,
        offset: { dx: 0, dy: 0 },
      });
    },
    [tool, selectedIds, onSelectionChange, onSeatsMove, toWorld],
  );

  const handlePointerMove = useCallback(
    (event: React.PointerEvent<SVGSVGElement>) => {
      if (drag.kind === "pan") {
        setTransform({
          x: drag.startTransform.x + (event.clientX - drag.startClientX),
          y: drag.startTransform.y + (event.clientY - drag.startClientY),
          scale: drag.startTransform.scale,
        });
      } else if (drag.kind === "marquee") {
        setDrag({ ...drag, currentWorld: toWorld(event.clientX, event.clientY) });
      } else if (drag.kind === "move") {
        const world = toWorld(event.clientX, event.clientY);
        setDrag({
          ...drag,
          offset: { dx: world.x - drag.startWorld.x, dy: world.y - drag.startWorld.y },
        });
      }
    },
    [drag, toWorld],
  );

  const handlePointerUp = useCallback(() => {
    if (drag.kind === "marquee") {
      const left = Math.min(drag.startWorld.x, drag.currentWorld.x);
      const right = Math.max(drag.startWorld.x, drag.currentWorld.x);
      const top = Math.min(drag.startWorld.y, drag.currentWorld.y);
      const bottom = Math.max(drag.startWorld.y, drag.currentWorld.y);
      const withinBox = seats.filter(
        (seat) => seat.x >= left && seat.x <= right && seat.y >= top && seat.y <= bottom,
      );
      if (withinBox.length > 0 || left !== right || top !== bottom) {
        onSelectionChange(new Set(withinBox.map((seat) => seat.id)));
      }
    } else if (drag.kind === "move" && (drag.offset.dx !== 0 || drag.offset.dy !== 0)) {
      onSeatsMove?.(drag.seatIds, drag.offset.dx, drag.offset.dy);
    }
    setDrag({ kind: "none" });
  }, [drag, seats, onSelectionChange, onSeatsMove]);

  const marqueeRect =
    drag.kind === "marquee"
      ? {
          x: Math.min(drag.startWorld.x, drag.currentWorld.x),
          y: Math.min(drag.startWorld.y, drag.currentWorld.y),
          width: Math.abs(drag.currentWorld.x - drag.startWorld.x),
          height: Math.abs(drag.currentWorld.y - drag.startWorld.y),
        }
      : null;

  return (
    <div
      ref={containerRef}
      className={className}
      style={{ touchAction: "none", cursor: tool === "pan" ? "grab" : "default" }}
    >
      <svg
        ref={svgRef}
        width="100%"
        height="100%"
        onWheel={handleWheel}
        onPointerDown={handleBackgroundPointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        role="img"
        aria-label="Seat map"
      >
        <g transform={`translate(${transform.x}, ${transform.y}) scale(${transform.scale})`}>
          {visibleSeats.map((seat) => {
            const dragging = drag.kind === "move" && drag.seatIds.includes(seat.id);
            const renderedSeat = dragging
              ? { ...seat, x: seat.x + drag.offset.dx, y: seat.y + drag.offset.dy }
              : seat;
            return (
              <g key={seat.id} onPointerDown={(event) => handleSeatPointerDown(event, seat)}>
                <SeatNode
                  seat={renderedSeat}
                  selected={selectedIds.has(seat.id)}
                  radius={seatRadius}
                />
              </g>
            );
          })}
          {marqueeRect && (
            <rect
              x={marqueeRect.x}
              y={marqueeRect.y}
              width={marqueeRect.width}
              height={marqueeRect.height}
              fill="rgba(79, 70, 229, 0.1)"
              stroke="var(--color-ring)"
              strokeWidth={1 / transform.scale}
            />
          )}
        </g>
      </svg>
    </div>
  );
}
