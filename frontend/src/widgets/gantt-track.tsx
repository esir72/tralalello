import { useEffect, useRef, useState } from "react";
import {
  iso,
  short,
  shift,
  type Mode,
  type Plan,
  type Row,
  type Task,
} from "./gantt-model";

export type Change = {
  task: Task;
  start: string | null;
  due: string | null;
  undo?: boolean;
};
type Drag = { from: number; mode: Mode; row: Row; to: number; x: number };

export function Track({
  row,
  first,
  px,
  edit,
  change,
  busy,
}: {
  row: Row;
  first: number;
  px: number;
  edit: (plan: Plan) => void;
  change: (change: Change) => void;
  busy: boolean;
}) {
  const { task, started, finished, until, actual } = row;
  const [drag, draw] = useState<Drag>();
  const active = !!drag;
  const skip = useRef(false);
  const [hover, mark] = useState<number>();
  useEffect(() => {
    if (!active) return;
    function cancel() {
      skip.current = true;
      draw(undefined);
    }
    function key(e: KeyboardEvent) {
      if (e.key === "Escape") cancel();
    }
    window.addEventListener("keydown", key);
    window.addEventListener("blur", cancel);
    return () => {
      window.removeEventListener("keydown", key);
      window.removeEventListener("blur", cancel);
    };
  }, [active]);
  const point = (el: HTMLElement, x: number) =>
    first +
    Math.max(
      0,
      Math.min(
        Math.floor(el.clientWidth / px) - 1,
        Math.floor((x - el.getBoundingClientRect().left) / px),
      ),
    );
  const draft =
    drag && drag.from !== drag.to
      ? shift(drag.row, drag.mode, drag.from, drag.to)
      : null;
  const due = draft ? draft.due : row.due;
  const start = draft ? draft.start : row.planned;
  const range = (from: number, to: number) => ({
    left: (from - first) * px,
    width: (to - from + 1) * px,
  });
  const center = (n: number) => ({ left: (n - first + 0.5) * px });
  const label =
    [
      due !== null
        ? (start !== null ? "План · " + short(iso(start)) + " — " : "Срок · ") +
          short(iso(due))
        : "",
      actual && "Факт · " + actual,
    ]
      .filter(Boolean)
      .join(" / ") || "Без дат";
  const contrast = finished !== null ? "#188463" : "#1972c5";
  return (
    <button
      type="button"
      className="g-track"
      data-drag={drag?.mode}
      disabled={busy}
      aria-label={"Изменить даты задачи №" + task.number + ", " + label}
      title={
        label + " · Тяните полосу для переноса или край для изменения периода"
      }
      onPointerDown={(e) => {
        skip.current = false;
        if (e.pointerType !== "mouse" || e.button !== 0) return;
        const from = point(e.currentTarget, e.clientX);
        const target = (e.target as HTMLElement).closest<HTMLElement>(
          "[data-mode]",
        );
        const mode = (target?.dataset.mode ?? "create") as Mode;
        e.currentTarget.setPointerCapture(e.pointerId);
        draw({ row, mode, from, to: from, x: e.clientX });
      }}
      onPointerMove={(e) => {
        if (e.pointerType !== "mouse") return;
        const to = point(e.currentTarget, e.clientX);
        if (drag) {
          if (!(e.buttons & 1)) {
            draw(undefined);
            return;
          }
          const delta = Math.round((e.clientX - drag.x) / px);
          const next =
            Math.abs(e.clientX - drag.x) < 4
              ? drag.from
              : drag.mode === "create"
                ? to
                : drag.from + delta;
          if (next !== drag.to) draw({ ...drag, to: next });
        } else if (!task.due) mark(to);
      }}
      onPointerLeave={() => mark(undefined)}
      onPointerUp={(e) => {
        if (!drag || e.button !== 0) return;
        if (draft) {
          skip.current = true;
          change({
            task: drag.row.task,
            start: draft.start === null ? null : iso(draft.start),
            due: iso(draft.due),
          });
        }
        draw(undefined);
      }}
      onPointerCancel={() => {
        skip.current = true;
        draw(undefined);
      }}
      onLostPointerCapture={() => draw(undefined)}
      onClick={(e) => {
        if (!skip.current || e.detail === 0) {
          const date =
            !task.due && e.detail
              ? iso(point(e.currentTarget, e.clientX))
              : undefined;
          edit({ task, actual, start: date, end: date });
        }
        skip.current = false;
      }}
    >
      {due !== null && start !== null && (
        <span className="g-bar" data-mode="move" style={range(start, due)}>
          {(due - start + 1) * px >= 24 && (
            <>
              <i data-mode="left" />
              <i data-mode="right" />
            </>
          )}
          {(due - start + 1) * px > 92 && <b>{task.title}</b>}
        </span>
      )}
      {started !== null && until !== null && (
        <span
          className="g-actual"
          style={{ ...range(started, until), background: contrast }}
        />
      )}
      {started !== null && until !== null && due !== null && until > due && (
        <span
          className="g-late"
          style={range(Math.max(started, due + 1), until)}
        />
      )}
      {due !== null && start === null && (
        <span className="g-milestone" data-mode="move" style={center(due)}>
          <i data-mode="left" />
          <span className="g-diamond" />
          <b>{task.title}</b>
          <i data-mode="right" />
        </span>
      )}
      {finished !== null && (
        <span className="g-done" style={center(finished)}>
          ✓
        </span>
      )}
      {!drag && hover !== undefined && !task.due && (
        <span className="g-hover" style={center(hover)}>
          +
        </span>
      )}
      {draft && (
        <span className="g-preview" style={center(drag!.to)}>
          {start !== null ? short(iso(start)) + " — " : ""}
          {short(iso(due!))}
        </span>
      )}
    </button>
  );
}
