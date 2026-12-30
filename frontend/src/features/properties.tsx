import { LabelPicker } from "./labels";
import { useState } from "react";
import { useQueries } from "@tanstack/react-query";
import { api, type Model } from "../shared/api";
import { Button, Field } from "../shared/ui";
import { CalendarDays, ListChecks, X, Paperclip } from "lucide-react";
type Draft = { task?: Model["Task"]; bid?: string };
export function usePeople({ task, bid }: Draft) {
  const boards = useQueries({
    queries: (task?.placements ?? (bid ? [{ board_id: bid }] : [])).map(
      ({ board_id: bid }) => ({
        queryKey: ["board", bid, "members"],
        queryFn: async () =>
          (
            await api.GET("/api/v1/boards/{bid}/members", {
              params: { path: { bid } },
            })
          ).data ?? [],
      }),
    ),
  });
  return new Map(
    boards.flatMap((b) => b.data ?? []).map((p) => [p.id, p.name]),
  );
}
export function Dates({
  start,
  due,
}: {
  start?: string | null;
  due?: string | null;
}) {
  const [first, setFirst] = useState(start ?? "");
  return (
    <div className="fields">
      <Field
        type="date"
        name="start_date"
        label="Начало по плану"
        value={first}
        onChange={(event) => setFirst(event.target.value)}
      />
      <Field
        type="date"
        name="due"
        label="Срок"
        defaultValue={due ?? ""}
        required={!!first}
        min={first || undefined}
      />
    </div>
  );
}

export function Properties({ task, bid }: Draft) {
  const people = usePeople({ task, bid });
  const [items, update] = useState(() =>
    (task?.checklist ?? []).map((item) => ({
      text: String(item.text),
      done: !!item.done,
    })),
  );
  return (
    <>
      <div className="fields">
        <label>
          Приоритет
          <select name="priority" defaultValue={task?.priority ?? "normal"}>
            <option value="low">Низкий</option>
            <option value="normal">Обычный</option>
            <option value="high">Высокий</option>
          </select>
        </label>
      </div>
      <Dates start={task?.start_date} due={task?.due} />
      <label>
        Исполнитель
        <select name="assignee" defaultValue="keep">
          <option value="keep">{task?.assigned_name ?? "Не назначен"}</option>
          {task?.assignee && <option value="">Снять назначение</option>}
          {[...people]
            .filter(([id]) => id !== task?.assignee)
            .map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
        </select>
      </label>
      <LabelPicker task={task} bid={bid} />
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
  const selected: { name: string; color: string }[] = JSON.parse(
    String(form.get("labels")),
  );
  return {
    assignee: String(form.get("assignee")),
    priority: form.get("priority") as Model["Properties"]["priority"],
    due: String(form.get("due")) || null,
    start_date: String(form.get("start_date") || "") || null,
    labels: selected.map((item) => item.name),
    label_colors: Object.fromEntries(
      selected.map((item) => [item.name, item.color]),
    ),
    checklist: JSON.parse(String(form.get("items"))),
  };
}
export function Meta({ task: t }: { task: Model["Task"] }) {
  return (
    <>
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
      {t.attachment_count > 0 && (
        <small
          className="row"
          title={"Вложений: " + t.attachment_count}
          aria-label={"Вложений: " + t.attachment_count}
        >
          <Paperclip aria-hidden="true" />
          {t.attachment_count}
        </small>
      )}
      {t.assigned_name && (
        <span
          className="avatar ml-auto assignee"
          title={t.assigned_name}
          style={
            {
              "--hue": parseInt(t.assignee?.slice(0, 6) ?? "0", 16) % 360,
            } as React.CSSProperties
          }
        >
          {t.assigned_name.trim()[0]}
          <span>{t.assigned_name.trim().split(/\s+/)[1]?.[0]}</span>
        </span>
      )}
    </>
  );
}
