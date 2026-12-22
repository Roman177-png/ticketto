import type { EditorRow, EditorSeat } from "@/features/venue-editor/types";

export interface GenerateRowsParams {
  rowCount: number;
  seatsPerRow: number;
  startRowLabel: string;
  startSeatNumber: number;
  originX: number;
  originY: number;
  seatSpacing: number;
  rowSpacing: number;
  /** 0 means straight rows; otherwise seats are placed along a circular arc spanning this many degrees. */
  arcDegrees: number;
}

function makeId(): string {
  return crypto.randomUUID();
}

/**
 * Increments a row label the way a spreadsheet increments column letters:
 * A, B, ..., Z, AA, AB, ... Non-letter labels fall back to plain numeric increments.
 */
export function nextRowLabel(label: string, step: number): string {
  if (!/^[A-Za-z]+$/.test(label)) {
    const asNumber = Number.parseInt(label, 10);
    return Number.isNaN(asNumber) ? label : String(asNumber + step);
  }

  const upper = label.toUpperCase();
  let value = 0;
  for (const char of upper) {
    value = value * 26 + (char.charCodeAt(0) - 64);
  }
  value += step;

  let result = "";
  while (value > 0) {
    const remainder = (value - 1) % 26;
    result = String.fromCharCode(65 + remainder) + result;
    value = Math.floor((value - 1) / 26);
  }
  return result;
}

function straightRowSeats(params: GenerateRowsParams, rowIndex: number): EditorSeat[] {
  const { seatsPerRow, startSeatNumber, originX, originY, seatSpacing, rowSpacing } = params;
  const rowWidth = (seatsPerRow - 1) * seatSpacing;
  const y = originY + rowIndex * rowSpacing;

  return Array.from({ length: seatsPerRow }, (_, seatIndex) => ({
    id: makeId(),
    label: String(startSeatNumber + seatIndex),
    x: originX - rowWidth / 2 + seatIndex * seatSpacing,
    y,
    seatType: "standard",
  }));
}

function arcRowSeats(params: GenerateRowsParams, rowIndex: number): EditorSeat[] {
  const { seatsPerRow, startSeatNumber, originX, originY, rowSpacing, arcDegrees } = params;
  const radius = rowSpacing * (rowIndex + 1);
  const angleStep = seatsPerRow > 1 ? arcDegrees / (seatsPerRow - 1) : 0;
  const startAngleDeg = -90 - arcDegrees / 2;

  return Array.from({ length: seatsPerRow }, (_, seatIndex) => {
    const angleRad = ((startAngleDeg + seatIndex * angleStep) * Math.PI) / 180;
    return {
      id: makeId(),
      label: String(startSeatNumber + seatIndex),
      x: originX + radius * Math.cos(angleRad),
      y: originY + radius * Math.sin(angleRad),
      seatType: "standard",
    };
  });
}

export function generateRows(params: GenerateRowsParams): EditorRow[] {
  if (params.rowCount < 1 || params.seatsPerRow < 1) {
    return [];
  }

  return Array.from({ length: params.rowCount }, (_, rowIndex) => ({
    id: makeId(),
    name: nextRowLabel(params.startRowLabel, rowIndex),
    seats:
      params.arcDegrees > 0
        ? arcRowSeats(params, rowIndex)
        : straightRowSeats(params, rowIndex),
  }));
}
