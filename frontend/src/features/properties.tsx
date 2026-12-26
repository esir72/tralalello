import { useState } from "react";
import { useQueries } from "@tanstack/react-query";
import { api, type Model } from "../shared/api";
import { Button, Field } from "../shared/ui";
import { CalendarDays, ListChecks, X, ArrowUp, ArrowDown } from "lucide-react";
export function usePeople({ task }: { task: Model["Task"] }) {
  const boards = useQueries({
    queries: task.placements.map(({ board_id: bid }) => ({
      queryKey: ["board", bid, "members"],
      queryFn: async () =>
        (
          await api.GET("/api/v1/boards/{bid}/members", {
            params: { path: { bid } },
          })
        ).data ?? [],
    })),
  });
  return new Map(
    boards.flatMap((b) => b.data ?? []).map((p) => [p.id, p.name]),
  );
}
export function Properties({ task }: { task: Model["Task"] }) {
  const people = usePeople({ task });
  const [items, update] = useState(() =>
    task.checklist.map((item) => ({
      text: String(item.text),
      done: !!item.done,
    })),
  );
  return (
    <>
      <div className="fields">
        <label>
          Приоритет
          <select name="priority" defaultValue={task.priority}>
            <option value="low">Низкий</option>
            <option value="normal">Обычный</option>
            <option value="high">Высокий</option>
          </select>
        </label>
        <Field
          type="date"
          name="due"
          label="Срок"
          defaultValue={task.due ?? ""}
        />
      </div>
      <label>
        Исполнитель
        <select name="assignee" defaultValue="keep">
          <option value="keep">{task.assigned_name ?? "Не назначен"}</option>
          {task.assignee && <option value="">Снять назначение</option>}
          {[...people]
            .filter(([id]) => id !== task.assignee)
            .map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
        </select>
      </label>
      <Field
        name="labels"
        label="Метки через запятую"
        defaultValue={task.labels.join(", ")}
        placeholder="Дизайн, Интерфейс"
      />
      <div className="grid gap-2">
        {items.map((item, i) => (
          <div className="row" key={i}>
            <input
              aria-label="Выполнено"
              type="checkbox"
              checked={item.done}
              onChange={() =>
                update(
                  items.map((j, n) => (n === i ? { ...j, done: !j.done } : j)),
                )
              }
            />
            <input
              aria-label="Пункт"
              maxLength={200}
              value={item.text}
              onChange={(e) =>
                update(
                  items.map((j, n) =>
                    n === i ? { ...j, text: e.target.value } : j,
                  ),
                )
              }
            />
            <Button
              aria-label="Убрать пункт"
              onClick={() => update(items.filter((_, n) => n !== i))}
            >
              <X />
            </Button>
          </div>
        ))}
        <input
          type="hidden"
          name="items"
          value={JSON.stringify(items.filter((i) => i.text.trim()))}
        />
        <Button
          className="outlineBtn"
          disabled={items.length >= 60}
          onClick={() => update([...items, { text: "", done: false }])}
        >
          Добавить пункт чек-листа
        </Button>
      </div>
    </>
  );
}
export function fields(form: FormData): Model["Properties"] {
  return {
    assignee: String(form.get("assignee")),
    priority: form.get("priority") as Model["Properties"]["priority"],
    due: String(form.get("due")) || null,
    labels: String(form.get("labels"))
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean),
    checklist: JSON.parse(String(form.get("items"))),
  };
}
export function Labels({ task }: { task: Model["Task"] }) {
  return task.labels.length ? (
    <div className="row flex-wrap">
      {task.labels.map((label, i) => (
        <span className={"label tone" + (label.charCodeAt(0) % 5)} key={i}>
          {label}
        </span>
      ))}
    </div>
  ) : null;
}
export function Meta({ task: t }: { task: Model["Task"] }) {
  return (
    <>
      {t.priority === "high" ? (
        <ArrowUp color="#ba382a" aria-label="Высокий" />
      ) : t.priority === "low" ? (
        <ArrowDown aria-label="Низкий" />
      ) : null}
      {t.due && (
        <small className="row">
          <CalendarDays />
          {new Date(t.due + "T00:00:00").toLocaleDateString("ru", {
            day: "numeric",
            month: "short",
          })}
        </small>
      )}
      {t.checklist.length > 0 && (
        <small className="row">
          <ListChecks />
          {t.checklist.filter((x) => x.done).length}/{t.checklist.length}
        </small>
      )}
      {t.assigned_name && (
        <span className="avatar ml-auto" title={t.assigned_name}>
          {t.assigned_name[0]}
        </span>
      )}
    </>
  );
}
