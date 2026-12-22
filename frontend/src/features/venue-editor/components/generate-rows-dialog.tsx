import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { generateRows } from "@/features/venue-editor/lib/generate-rows";
import type { EditorRow } from "@/features/venue-editor/types";

const schema = z.object({
  rowCount: z.coerce.number().int().min(1).max(500),
  seatsPerRow: z.coerce.number().int().min(1).max(500),
  startRowLabel: z.string().min(1).max(10),
  startSeatNumber: z.coerce.number().int().min(1),
  seatSpacing: z.coerce.number().min(1).max(500),
  rowSpacing: z.coerce.number().min(1).max(500),
  arcDegrees: z.coerce.number().min(0).max(359),
});
type FormInput = z.input<typeof schema>;
type FormValues = z.output<typeof schema>;

interface GenerateRowsDialogProps {
  sectionName: string;
  onGenerate: (rows: EditorRow[]) => void;
}

export function GenerateRowsDialog({ sectionName, onGenerate }: GenerateRowsDialogProps) {
  const [open, setOpen] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormInput, unknown, FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      rowCount: 10,
      seatsPerRow: 20,
      startRowLabel: "A",
      startSeatNumber: 1,
      seatSpacing: 24,
      rowSpacing: 28,
      arcDegrees: 0,
    },
  });

  const onSubmit = handleSubmit((values) => {
    const rows = generateRows({ ...values, originX: 0, originY: 0 });
    onGenerate(rows);
    setOpen(false);
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          Generate rows
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Generate rows in {sectionName}</DialogTitle>
          <DialogDescription>
            New rows are added below the section's origin — drag them into place afterwards.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="grid grid-cols-2 gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="rowCount">Rows</Label>
            <Input id="rowCount" type="number" min={1} {...register("rowCount")} />
            {errors.rowCount && (
              <p className="text-sm text-destructive">{errors.rowCount.message}</p>
            )}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="seatsPerRow">Seats per row</Label>
            <Input id="seatsPerRow" type="number" min={1} {...register("seatsPerRow")} />
            {errors.seatsPerRow && (
              <p className="text-sm text-destructive">{errors.seatsPerRow.message}</p>
            )}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="startRowLabel">First row label</Label>
            <Input id="startRowLabel" {...register("startRowLabel")} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="startSeatNumber">First seat number</Label>
            <Input id="startSeatNumber" type="number" min={1} {...register("startSeatNumber")} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="seatSpacing">Seat spacing</Label>
            <Input id="seatSpacing" type="number" min={1} {...register("seatSpacing")} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="rowSpacing">Row spacing</Label>
            <Input id="rowSpacing" type="number" min={1} {...register("rowSpacing")} />
          </div>
          <div className="col-span-2 flex flex-col gap-2">
            <Label htmlFor="arcDegrees">Arc (0 = straight rows)</Label>
            <Input id="arcDegrees" type="number" min={0} max={359} {...register("arcDegrees")} />
          </div>
          <DialogFooter className="col-span-2">
            <Button type="submit">Generate</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
