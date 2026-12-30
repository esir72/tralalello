import { ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import { useRef } from "react";
import type { Model } from "../shared/api";
import { Button } from "../shared/ui";

export function ColumnSwitcher({
  columns,
  index,
  count,
  create,
}: {
  columns: Model["Column"][];
  index: number;
  count: number;
  create: () => void;
}) {
  const root = useRef<HTMLDivElement>(null);
  const column = columns[index];
  if (!column) return null;
  function go(to: number, focus = false) {
    const target = root.current?.closest(".lanes")?.children[to];
    if (!target) return;
    if (focus) target.querySelector("select")?.focus({ preventScroll: true });
    target.scrollIntoView({ block: "nearest", inline: "start" });
  }
  return (
    <div ref={root} className="column-switcher">
      <Button
        aria-label="Предыдущая колонка"
        disabled={index === 0}
        onClick={(event) => go(index - 1, event.detail === 0)}
      >
        <ChevronLeft />
      </Button>
      <div className="column-choice">
        <div className="row">
          <span className="statusdot" style={{ borderColor: column.color }} />
          <strong className="truncate">{column.title}</strong>
          <ChevronDown />
        </div>
        <small>
          {index + 1} из {columns.length} · Задач: {count}
        </small>
        <select
          aria-label="Выбрать колонку"
          value={column.id}
          onChange={(event) => {
            const id = event.target.value;
            if (id === "new") create();
            else go(columns.findIndex((c) => c.id === id));
          }}
        >
          {columns.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
          <option value="new">＋ Добавить колонку</option>
        </select>
      </div>
      <Button
        data-tour="switch"
        aria-label="Следующая колонка"
        disabled={index === columns.length - 1}
        onClick={(event) => go(index + 1, event.detail === 0)}
      >
        <ChevronRight />
      </Button>
    </div>
  );
}
