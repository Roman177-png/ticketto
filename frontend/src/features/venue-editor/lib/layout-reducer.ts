import type { EditorLayout, EditorRow, EditorSeat, EditorZone } from "@/features/venue-editor/types";

export type LayoutAction =
  | { type: "set_layout"; layout: EditorLayout }
  | { type: "add_section"; id: string; name: string }
  | { type: "rename_section"; sectionId: string; name: string }
  | { type: "remove_section"; sectionId: string }
  | { type: "add_rows"; sectionId: string; rows: EditorRow[] }
  | { type: "move_seats"; seatIds: Set<string>; dx: number; dy: number }
  | { type: "remove_seats"; seatIds: Set<string> }
  | { type: "add_zone"; zone: EditorZone }
  | { type: "update_zone"; zoneId: string; name: string; capacity: number }
  | { type: "remove_zone"; zoneId: string };

function mapSeats(
  layout: EditorLayout,
  fn: (seat: EditorSeat) => EditorSeat,
): EditorLayout {
  return {
    ...layout,
    sections: layout.sections.map((section) => ({
      ...section,
      rows: section.rows.map((row) => ({ ...row, seats: row.seats.map(fn) })),
    })),
  };
}

function filterSeats(
  layout: EditorLayout,
  predicate: (seat: EditorSeat) => boolean,
): EditorLayout {
  return {
    ...layout,
    sections: layout.sections.map((section) => ({
      ...section,
      rows: section.rows.map((row) => ({ ...row, seats: row.seats.filter(predicate) })),
    })),
  };
}

export function layoutReducer(layout: EditorLayout, action: LayoutAction): EditorLayout {
  switch (action.type) {
    case "set_layout":
      return action.layout;

    case "add_section":
      return {
        ...layout,
        sections: [...layout.sections, { id: action.id, name: action.name, rows: [] }],
      };

    case "rename_section":
      return {
        ...layout,
        sections: layout.sections.map((section) =>
          section.id === action.sectionId ? { ...section, name: action.name } : section,
        ),
      };

    case "remove_section":
      return {
        ...layout,
        sections: layout.sections.filter((section) => section.id !== action.sectionId),
      };

    case "add_rows":
      return {
        ...layout,
        sections: layout.sections.map((section) =>
          section.id === action.sectionId
            ? { ...section, rows: [...section.rows, ...action.rows] }
            : section,
        ),
      };

    case "move_seats":
      return mapSeats(layout, (seat) =>
        action.seatIds.has(seat.id)
          ? { ...seat, x: seat.x + action.dx, y: seat.y + action.dy }
          : seat,
      );

    case "remove_seats":
      return filterSeats(layout, (seat) => !action.seatIds.has(seat.id));

    case "add_zone":
      return { ...layout, zones: [...layout.zones, action.zone] };

    case "update_zone":
      return {
        ...layout,
        zones: layout.zones.map((zone) =>
          zone.id === action.zoneId ? { ...zone, name: action.name, capacity: action.capacity } : zone,
        ),
      };

    case "remove_zone":
      return { ...layout, zones: layout.zones.filter((zone) => zone.id !== action.zoneId) };

    default:
      return layout;
  }
}
