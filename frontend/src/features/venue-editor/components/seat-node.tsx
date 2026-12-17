import { memo } from "react";

export interface CanvasSeat {
  id: string;
  x: number;
  y: number;
  label: string;
  fill: string;
}

interface SeatNodeProps {
  seat: CanvasSeat;
  selected: boolean;
  radius: number;
}

function SeatNodeImpl({ seat, selected, radius }: SeatNodeProps) {
  return (
    <g transform={`translate(${seat.x}, ${seat.y})`}>
      <circle
        r={radius}
        fill={seat.fill}
        stroke={selected ? "var(--color-ring)" : "rgba(0,0,0,0.15)"}
        strokeWidth={selected ? 2 : 1}
      >
        <title>{seat.label}</title>
      </circle>
    </g>
  );
}

export const SeatNode = memo(SeatNodeImpl, (prev, next) => {
  return (
    prev.selected === next.selected &&
    prev.radius === next.radius &&
    prev.seat.x === next.seat.x &&
    prev.seat.y === next.seat.y &&
    prev.seat.label === next.seat.label &&
    prev.seat.fill === next.seat.fill
  );
});
