/** Undo/redo for the Draft Lab used-champion list. Pure functions, no React. */
export interface History {
  past: string[][];
  present: string[];
  future: string[][];
}

export const emptyHistory = (present: string[] = []): History => ({ past: [], present, future: [] });

export function commit(h: History, next: string[]): History {
  if (next.length === h.present.length && next.every((c, i) => c === h.present[i])) return h;
  return { past: [...h.past, h.present], present: next, future: [] };
}

export function undo(h: History): History {
  if (h.past.length === 0) return h;
  const prev = h.past[h.past.length - 1];
  return { past: h.past.slice(0, -1), present: prev, future: [h.present, ...h.future] };
}

export function redo(h: History): History {
  if (h.future.length === 0) return h;
  const [next, ...rest] = h.future;
  return { past: [...h.past, h.present], present: next, future: rest };
}
