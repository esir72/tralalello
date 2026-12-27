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
        <Field
          type="date"
          name="due"
          label="Срок"
          defaultValue={task?.due ?? ""}
        />
      </div>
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
      <Field
        name="labels"
        label="Метки через запятую"
        defaultValue={task?.labels.join(", ")}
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
const labelColors = [
  "#579dff",
  "#f5b84b",
  "#45c6df",
  "#e996ba",
  "#55c594",
  "#ff9958",
  "#a58aec",
  "#f27779",
  "#84c85a",
  "#8aacc9",
  "#e47fc6",
];

function labelColor(name: string) {
  let hash = 0;
  for (const char of name.toLowerCase())
    hash = (hash * 29 + char.charCodeAt(0)) >>> 0;
  return labelColors[hash % labelColors.length]!;
}

export function Labels({
  task,
  compact,
  toggle,
}: {
  task: Model["Task"];
  compact?: boolean;
  toggle?: () => void;
}) {
  if (!task.labels.length) return null;
  return (
    <div className={toggle ? "card-labels" : "row flex-wrap"}>
      {task.labels.map((label, i) => {
        const color = labelColor(label);
        return toggle ? (
          <button
            type="button"
            className="label-toggle"
            key={i}
            title={label}
            aria-label={
              label +
              " — " +
              (compact ? "показать названия меток" : "скрыть названия меток")
            }
            aria-pressed={!compact}
            onClick={toggle}
          >
            <span
              className={compact ? "label-strip" : "label"}
              style={{ backgroundColor: color }}
            >
              {compact ? null : label}
            </span>
          </button>
        ) : (
          <span className="label" style={{ backgroundColor: color }} key={i}>
            {label}
          </span>
        );
      })}
    </div>
  );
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
        <span className="avatar ml-auto" title={t.assigned_name}>
          {t.assigned_name[0]}
        </span>
      )}
    </>
  );
}
