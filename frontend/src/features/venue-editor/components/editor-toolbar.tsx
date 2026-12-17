import { Hand, MousePointer2, Redo2, Save, Trash2, Undo2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import type { CanvasTool } from "@/features/venue-editor/components/seat-canvas";

interface EditorToolbarProps {
  tool: CanvasTool;
  onToolChange: (tool: CanvasTool) => void;
  canUndo: boolean;
  canRedo: boolean;
  onUndo: () => void;
  onRedo: () => void;
  selectedCount: number;
  onDeleteSelected: () => void;
  seatCount: number;
  onSave: () => void;
  isSaving: boolean;
}

export function EditorToolbar({
  tool,
  onToolChange,
  canUndo,
  canRedo,
  onUndo,
  onRedo,
  selectedCount,
  onDeleteSelected,
  seatCount,
  onSave,
  isSaving,
}: EditorToolbarProps) {
  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-border bg-card p-3">
      <div className="flex gap-1 rounded-md border border-border p-1">
        <Button
          size="icon"
          variant={tool === "select" ? "secondary" : "ghost"}
          aria-label="Select tool"
          onClick={() => onToolChange("select")}
        >
          <MousePointer2 className="size-4" />
        </Button>
        <Button
          size="icon"
          variant={tool === "pan" ? "secondary" : "ghost"}
          aria-label="Pan tool"
          onClick={() => onToolChange("pan")}
        >
          <Hand className="size-4" />
        </Button>
      </div>

      <Button size="icon" variant="ghost" aria-label="Undo" disabled={!canUndo} onClick={onUndo}>
        <Undo2 className="size-4" />
      </Button>
      <Button size="icon" variant="ghost" aria-label="Redo" disabled={!canRedo} onClick={onRedo}>
        <Redo2 className="size-4" />
      </Button>

      <Button
        size="sm"
        variant="ghost"
        disabled={selectedCount === 0}
        onClick={onDeleteSelected}
        className="gap-1"
      >
        <Trash2 className="size-4" />
        Delete {selectedCount > 0 ? `(${selectedCount})` : ""}
      </Button>

      <span className="ml-auto text-sm text-muted-foreground">{seatCount} seats</span>

      <Button size="sm" onClick={onSave} isLoading={isSaving} className="gap-1">
        <Save className="size-4" />
        Save layout
      </Button>
    </div>
  );
}
