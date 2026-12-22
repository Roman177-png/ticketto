import { Trash2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AddSectionDialog } from "@/features/venue-editor/components/add-section-dialog";
import { GenerateRowsDialog } from "@/features/venue-editor/components/generate-rows-dialog";
import type { LayoutAction } from "@/features/venue-editor/lib/layout-reducer";
import type { EditorSection } from "@/features/venue-editor/types";

interface SectionsPanelProps {
  sections: EditorSection[];
  dispatch: (action: LayoutAction) => void;
}

function SectionRow({
  section,
  dispatch,
}: {
  section: EditorSection;
  dispatch: (action: LayoutAction) => void;
}) {
  const [editing, setEditing] = useState(false);
  const seatCount = section.rows.reduce((total, row) => total + row.seats.length, 0);

  return (
    <div className="flex flex-col gap-2 rounded-lg border border-border p-3">
      <div className="flex items-center justify-between gap-2">
        {editing ? (
          <Input
            autoFocus
            defaultValue={section.name}
            onBlur={(event) => {
              dispatch({ type: "rename_section", sectionId: section.id, name: event.target.value });
              setEditing(false);
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter") event.currentTarget.blur();
            }}
            className="h-8"
          />
        ) : (
          <button
            type="button"
            className="truncate text-left font-medium hover:underline"
            onClick={() => setEditing(true)}
          >
            {section.name}
          </button>
        )}
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Delete section ${section.name}`}
          onClick={() => dispatch({ type: "remove_section", sectionId: section.id })}
        >
          <Trash2 className="size-4" />
        </Button>
      </div>
      <p className="text-xs text-muted-foreground">
        {section.rows.length} rows &middot; {seatCount} seats
      </p>
      <GenerateRowsDialog
        sectionName={section.name}
        onGenerate={(rows) => dispatch({ type: "add_rows", sectionId: section.id, rows })}
      />
    </div>
  );
}

export function SectionsPanel({ sections, dispatch }: SectionsPanelProps) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h2 className="font-display text-sm font-semibold uppercase text-muted-foreground">
          Sections
        </h2>
        <AddSectionDialog
          onAdd={(name) => dispatch({ type: "add_section", id: crypto.randomUUID(), name })}
        />
      </div>
      {sections.length === 0 && (
        <p className="text-sm text-muted-foreground">Add a section to start generating rows.</p>
      )}
      <div className="flex flex-col gap-2">
        {sections.map((section) => (
          <SectionRow key={section.id} section={section} dispatch={dispatch} />
        ))}
      </div>
    </div>
  );
}
