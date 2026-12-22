import { describe, expect, it } from "vitest";

import { generateRows, nextRowLabel } from "@/features/venue-editor/lib/generate-rows";

describe("nextRowLabel", () => {
  it("increments single letters", () => {
    expect(nextRowLabel("A", 1)).toBe("B");
    expect(nextRowLabel("A", 2)).toBe("C");
  });

  it("rolls over from Z to AA", () => {
    expect(nextRowLabel("Z", 1)).toBe("AA");
    expect(nextRowLabel("Y", 1)).toBe("Z");
  });

  it("increments multi-letter labels", () => {
    expect(nextRowLabel("AA", 1)).toBe("AB");
    expect(nextRowLabel("AZ", 1)).toBe("BA");
  });

  it("falls back to numeric increment for numeric labels", () => {
    expect(nextRowLabel("1", 1)).toBe("2");
    expect(nextRowLabel("10", 5)).toBe("15");
  });
});

describe("generateRows", () => {
  const baseParams = {
    rowCount: 3,
    seatsPerRow: 5,
    startRowLabel: "A",
    startSeatNumber: 1,
    originX: 0,
    originY: 0,
    seatSpacing: 10,
    rowSpacing: 20,
    arcDegrees: 0,
  };

  it("produces the requested number of rows and seats per row", () => {
    const rows = generateRows(baseParams);

    expect(rows).toHaveLength(3);
    for (const row of rows) {
      expect(row.seats).toHaveLength(5);
    }
  });

  it("names rows sequentially starting from startRowLabel", () => {
    const rows = generateRows(baseParams);

    expect(rows.map((row) => row.name)).toEqual(["A", "B", "C"]);
  });

  it("labels seats sequentially starting from startSeatNumber", () => {
    const rows = generateRows({ ...baseParams, rowCount: 1, startSeatNumber: 10 });

    expect(rows[0].seats.map((seat) => seat.label)).toEqual(["10", "11", "12", "13", "14"]);
  });

  it("places straight rows on a grid centered on the x origin", () => {
    const rows = generateRows({ ...baseParams, rowCount: 1, seatsPerRow: 3, seatSpacing: 10 });

    expect(rows[0].seats.map((seat) => seat.x)).toEqual([-10, 0, 10]);
    expect(rows[0].seats.every((seat) => seat.y === 0)).toBe(true);
  });

  it("increases row y-offset by rowSpacing for straight rows", () => {
    const rows = generateRows({ ...baseParams, seatsPerRow: 1 });

    expect(rows.map((row) => row.seats[0].y)).toEqual([0, 20, 40]);
  });

  it("places arced rows on an arc of increasing radius", () => {
    const rows = generateRows({ ...baseParams, rowCount: 2, seatsPerRow: 3, arcDegrees: 90 });

    for (const [rowIndex, row] of rows.entries()) {
      const radius = 20 * (rowIndex + 1);
      for (const seat of row.seats) {
        const distance = Math.hypot(seat.x - 0, seat.y - 0);
        expect(distance).toBeCloseTo(radius, 5);
      }
    }
  });

  it("centers the arc symmetrically around the seat in the middle", () => {
    const rows = generateRows({ ...baseParams, rowCount: 1, seatsPerRow: 3, arcDegrees: 90 });

    const [left, middle, right] = rows[0].seats;
    expect(middle.x).toBeCloseTo(0, 5);
    expect(left.x).toBeCloseTo(-right.x, 5);
  });

  it("returns no rows for non-positive counts", () => {
    expect(generateRows({ ...baseParams, rowCount: 0 })).toHaveLength(0);
    expect(generateRows({ ...baseParams, seatsPerRow: 0 })).toHaveLength(0);
  });

  it("assigns a unique id to every generated seat and row", () => {
    const rows = generateRows(baseParams);
    const rowIds = rows.map((row) => row.id);
    const seatIds = rows.flatMap((row) => row.seats.map((seat) => seat.id));

    expect(new Set(rowIds).size).toBe(rowIds.length);
    expect(new Set(seatIds).size).toBe(seatIds.length);
  });
});
