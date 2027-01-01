import type { SeatTypeEnum, VenueLayoutInput } from "@/api/generated/models";

export interface EditorSeat {
  id: string;
  label: string;
  x: number;
  y: number;
  seatType: SeatTypeEnum;
}

export interface EditorRow {
  id: string;
  name: string;
  seats: EditorSeat[];
}

export interface EditorSection {
  id: string;
  name: string;
  rows: EditorRow[];
}

export interface EditorLayout {
  sections: EditorSection[];
}

function makeId(): string {
  return crypto.randomUUID();
}

export function createEmptyLayout(): EditorLayout {
  return { sections: [] };
}

export function fromVenueLayoutInput(input: VenueLayoutInput): EditorLayout {
  return {
    sections: (input.sections ?? []).map((section) => ({
      id: makeId(),
      name: section.name,
      rows: section.rows.map((row) => ({
        id: makeId(),
        name: row.name,
        seats: row.seats.map((seat) => ({
          id: makeId(),
          label: seat.label,
          x: seat.x,
          y: seat.y,
          seatType: seat.seat_type ?? "standard",
        })),
      })),
    })),
  };
}

export function toVenueLayoutInput(layout: EditorLayout): VenueLayoutInput {
  return {
    sections: layout.sections.map((section) => ({
      name: section.name,
      rows: section.rows.map((row) => ({
        name: row.name,
        seats: row.seats.map((seat) => ({
          label: seat.label,
          x: seat.x,
          y: seat.y,
          seat_type: seat.seatType,
        })),
      })),
    })),
  };
}

export function countSeats(layout: EditorLayout): number {
  return layout.sections.reduce(
    (total, section) =>
      total + section.rows.reduce((rowTotal, row) => rowTotal + row.seats.length, 0),
    0,
  );
}
