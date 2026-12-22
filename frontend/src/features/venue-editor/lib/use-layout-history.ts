import { useCallback, useMemo, useState } from "react";

import { type LayoutAction, layoutReducer } from "@/features/venue-editor/lib/layout-reducer";
import type { EditorLayout } from "@/features/venue-editor/types";

interface HistoryState {
  past: EditorLayout[];
  present: EditorLayout;
  future: EditorLayout[];
}

const HISTORY_LIMIT = 100;

export function useLayoutHistory(initial: EditorLayout) {
  const [history, setHistory] = useState<HistoryState>({
    past: [],
    present: initial,
    future: [],
  });

  const dispatch = useCallback((action: LayoutAction) => {
    setHistory((current) => {
      const next = layoutReducer(current.present, action);
      if (next === current.present) {
        return current;
      }
      if (action.type === "set_layout") {
        return { past: [], present: next, future: [] };
      }
      const past = [...current.past, current.present].slice(-HISTORY_LIMIT);
      return { past, present: next, future: [] };
    });
  }, []);

  const undo = useCallback(() => {
    setHistory((current) => {
      if (current.past.length === 0) return current;
      const previous = current.past[current.past.length - 1];
      return {
        past: current.past.slice(0, -1),
        present: previous,
        future: [current.present, ...current.future],
      };
    });
  }, []);

  const redo = useCallback(() => {
    setHistory((current) => {
      if (current.future.length === 0) return current;
      const [next, ...rest] = current.future;
      return { past: [...current.past, current.present], present: next, future: rest };
    });
  }, []);

  return useMemo(
    () => ({
      layout: history.present,
      dispatch,
      undo,
      redo,
      canUndo: history.past.length > 0,
      canRedo: history.future.length > 0,
    }),
    [history, dispatch, undo, redo],
  );
}
