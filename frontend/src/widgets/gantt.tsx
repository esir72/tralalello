import { useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  ChevronLeft,
  ChevronRight,
  Plus,
  ChevronDown,
  CalendarPlus,
} from "lucide-react";
import { Dates } from "../features/properties";
import { api, cache, type Model } from "../shared/api";
import { Button, Dialog, Problem } from "../shared/ui";
import "./gantt.css";

type Task = Model["Task"];
type Plan = { task: Task; actual?: string; start?: string; end?: string };
const day = 86400000;
const index = (iso: string) => Date.parse(iso) / day;
const iso = (n: number) => new Date(n * day).toISOString().slice(0, 10);
const date = new Intl.DateTimeFormat("ru", {
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});
const week = new Intl.DateTimeFormat("ru", {
  weekday: "short",
  timeZone: "UTC",
});
const period = new Intl.DateTimeFormat("ru", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
const short = (s: string) => date.format(index(s) * day);

function localDay(value: Date) {
  return Date.UTC(value.getFullYear(), value.getMonth(), value.getDate()) / day;
}

function timeline(task: Task, column: Model["Column"], today: number) {
  const place = task.placements.find((p) => p.column_id === column.id);
  const started = place?.started_at
    ? localDay(new Date(place.started_at))
    : null;
  const finished = place?.finished_at
    ? localDay(new Date(place.finished_at))
    : null;
  const due = task.due ? index(task.due) : null;
  const planned = task.start_date
    ? index(task.start_date)
    : started !== null && due !== null && started <= due
      ? started
      : null;
  const until =
    finished ?? (started !== null && !column.completed ? today : null);
  const actual =
    started !== null
      ? short(iso(started)) +
        " — " +
        (finished !== null
          ? short(iso(finished))
          : column.completed
            ? "дата неизвестна"
            : "сегодня")
      : finished !== null
        ? "Завершено " + short(iso(finished))
        : "";
  const late = due !== null && until !== null ? Math.max(0, until - due) : 0;
  return {
    task,
    started,
    finished,
    planned,
    until,
    actual,
    late,
    due,
    sort: planned ?? started ?? due ?? finished ?? Infinity,
  };
}

function Schedule({
  plan,
  close,
  saved,
}: {
  plan: Plan;
  close: () => void;
  saved: (n: number) => void;
}) {
  const { task, start, end } = plan;
  const save = useMutation({
    mutationFn: async (form: FormData) => {
      const due = String(form.get("due") || "") || null;
      await api.PATCH("/api/v1/tasks/{tid}", {
        params: { path: { tid: task.id } },
        body: {
          version: task.version,
          title: task.title,
          description: task.description,
          fields: {
            priority: task.priority as Model["Properties"]["priority"],
            assignee: "keep",
            labels: task.labels,
            label_colors: task.label_colors,
            checklist: task.checklist.map((item) => ({
              text: String(item.text),
              done: !!item.done,
            })),
            start_date: String(form.get("start_date") || "") || null,
            due,
          },
        },
      });
      return due;
    },
    onSuccess: (due) => {
      if (due) saved(index(due));
      close();
    },
    onSettled: () => cache.invalidateQueries(),
  });
  return (
    <Dialog title="Сроки задачи" close={close} dismissDisabled={save.isPending}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate(new FormData(e.currentTarget));
        }}
      >
        <strong>
          #{task.number} · {task.title}
        </strong>
        <Dates start={start ?? task.start_date} due={end ?? task.due} />
        <small>
          Если оставить начало пустым, план будет отсчитываться от перехода в «В
          работе». План общий для всех досок.
        </small>
        {plan.actual && (
          <p className="rounded-lg bg-mist p-3">
            Факт на этой доске · {plan.actual}
          </p>
        )}
        <Problem error={save.error} />
        <div className="row flex-wrap">
          <Button type="submit" className="primary" disabled={save.isPending}>
            Сохранить
          </Button>
          {task.due && (
            <Button
              disabled={save.isPending}
              onClick={() => save.mutate(new FormData())}
            >
              Убрать даты
            </Button>
          )}
        </div>
      </form>
    </Dialog>
  );
}

function Track({
  row,
  first,
  days,
  edit,
}: {
  row: ReturnType<typeof timeline>;
  first: number;
  days: number;
  edit: (plan: Plan) => void;
}) {
  const { task, started, finished, until, actual } = row;
  const selection = useRef<Plan | null>(null);
  const [drag, draw] = useState<{ from: number; to: number }>();
  const draft = drag && drag.from !== drag.to ? drag : undefined;
  const point = (el: HTMLElement, x: number) =>
    first +
    Math.min(
      days - 1,
      Math.max(
        0,
        Math.floor(
          ((x - el.getBoundingClientRect().left) * days) / el.clientWidth,
        ),
      ),
    );
  const due = draft ? Math.max(draft.from, draft.to) : row.due;
  const start = draft ? Math.min(draft.from, draft.to) : row.planned;
  const last = first + days - 1;
  function bar(from: number | null, to: number | null) {
    if (from === null || to === null || from > last || to < first || to < from)
      return null;
    const left = Math.max(first, from);
    return {
      left: ((left - first) / days) * 100 + "%",
      width: ((Math.min(last, to) - left + 1) / days) * 100 + "%",
    };
  }
  const plan = bar(start, due);
  const work = bar(started, until);
  const late =
    started !== null && due !== null
      ? bar(Math.max(started, due + 1), until)
      : null;
  const marker = (n: number | null) =>
    n !== null && first <= n && n <= last
      ? ((n - first + 0.5) / days) * 100 + "%"
      : null;
  const deadline = marker(due);
  const done = marker(finished);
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
  const nearest = due ?? finished ?? started;
  const offscreen = !plan && !work && !deadline && !done && nearest !== null;
  return (
    <button
      type="button"
      className="g-track"
      aria-label={"Изменить даты задачи №" + task.number + ", " + label}
      title={label + " · Нажмите для изменения или выделите период мышью"}
      onPointerDown={(e) => {
        selection.current = null;
        if (e.pointerType !== "mouse" || e.button !== 0) return;
        const from = point(e.currentTarget, e.clientX);
        e.currentTarget.setPointerCapture(e.pointerId);
        draw({ from, to: from });
      }}
      onPointerMove={(e) => {
        if (drag) {
          const to = point(e.currentTarget, e.clientX);
          if (to !== drag.to) draw({ ...drag, to });
        }
      }}
      onPointerUp={() => {
        if (draft)
          selection.current = {
            task,
            start: iso(Math.min(draft.from, draft.to)),
            end: iso(Math.max(draft.from, draft.to)),
          };
      }}
      onLostPointerCapture={() => draw(undefined)}
      onClick={() => {
        edit({ ...(selection.current ?? { task }), actual });
        selection.current = null;
        draw(undefined);
      }}
    >
      {plan && <span className="g-bar" style={plan} />}
      {work && (
        <span
          className="g-actual"
          style={{
            ...work,
            background: finished !== null ? "#188463" : "#1972c5",
          }}
        />
      )}
      {late && <span className="g-late" style={late} />}
      {deadline && !plan && (
        <span className="g-diamond" style={{ left: deadline }} />
      )}
      {done && (
        <span className="g-done" style={{ left: done }}>
          ✓
        </span>
      )}
      {nearest === null ? (
        <span className="g-unscheduled">
          <CalendarPlus />
          Запланировать
        </span>
      ) : offscreen ? (
        <span className={nearest < first ? "g-before" : "g-after"}>
          {nearest < first
            ? "← " + short(iso(nearest))
            : short(iso(nearest)) + " →"}
        </span>
      ) : null}
    </button>
  );
}

export function Gantt({
  columns,
  tasks,
  open,
  add,
}: {
  columns: Model["Column"][];
  tasks: (id: string) => Task[];
  open: (id: string) => void;
  add: (id: string) => void;
}) {
  const today = localDay(new Date());
  const [days, zoom] = useState(() =>
    matchMedia("(max-width:760px)").matches ? 7 : 14,
  );
  const scroll = useRef<HTMLDivElement>(null);
  const [first, setFirst] = useState(() => today - 1);
  const [plan, edit] = useState<Plan>();
  const [only, toggle] = useState(false);
  const [closed, fold] = useState<string[]>([]);
  const groups = columns.map((c) => ({
    c,
    items: tasks(c.id)
      .map((t) => timeline(t, c, today))
      .filter((row) => !only || row.sort !== Infinity)
      .sort((a, b) => a.sort - b.sort),
  }));
  const dates = Array.from({ length: days }, (_, i) => first + i);
  const title = period.formatRange(first * day, (first + days - 1) * day);
  function go(n: number) {
    scroll.current?.scrollTo({ left: 0 });
    setFirst(n);
  }
  function focus(n: number) {
    if (n < first || n >= first + days) go(n - 1);
  }
  return (
    <section className="gantt" aria-label="Диаграмма Ганта">
      <div className="g-controls">
        <Button aria-label="Предыдущий период" onClick={() => go(first - days)}>
          <ChevronLeft />
        </Button>
        <strong aria-live="polite">{title}</strong>
        <Button aria-label="Следующий период" onClick={() => go(first + days)}>
          <ChevronRight />
        </Button>
        <Button className="outlineBtn" onClick={() => go(today - 1)}>
          Сегодня
        </Button>
        <label>
          <input
            type="checkbox"
            checked={only}
            onChange={() => toggle(!only)}
          />
          Только с датами
        </label>
        <select
          aria-label="Масштаб диаграммы"
          value={days}
          onChange={(e) => {
            go(first);
            zoom(Number(e.target.value));
          }}
        >
          <option value={7}>Неделя</option>
          <option value={14}>2 недели</option>
          <option value={28}>4 недели</option>
        </select>
      </div>
      <div className="g-legend">
        <span>План</span>
        <span>Факт</span>
        <span>Просрочка</span>
        <span>◆ Срок</span>
        <span>✓ Готово</span>
      </div>
      <div ref={scroll} className="g-scroll">
        <div
          className="g-sheet"
          style={{ minWidth: "calc(var(--names) + " + days * 25 + "px)" }}
        >
          <div className="g-grid" aria-hidden>
            {dates.map((n) => (
              <i
                key={n}
                data-today={n === today}
                data-weekend={(n + 3) % 7 >= 5}
              />
            ))}
          </div>
          <div className="g-row g-header">
            <strong>Задачи</strong>
            <div>
              {dates.map((n) => (
                <span
                  key={n}
                  data-today={n === today}
                  data-weekend={(n + 3) % 7 >= 5}
                  title={period.format(n * day)}
                >
                  {week.format(n * day)}
                  <b>{new Date(n * day).getUTCDate()}</b>
                </span>
              ))}
            </div>
          </div>
          {groups.map(({ c, items }) => {
            const hidden = closed.includes(c.id);
            return (
              <section key={c.id}>
                <div className="g-group">
                  <div>
                    <button
                      type="button"
                      aria-expanded={!hidden}
                      onClick={() =>
                        fold(
                          hidden
                            ? closed.filter((id) => id !== c.id)
                            : [...closed, c.id],
                        )
                      }
                    >
                      {hidden ? <ChevronRight /> : <ChevronDown />}
                      <i style={{ background: c.color }} />
                      <strong>{c.title}</strong>
                      <small>{items.length}</small>
                    </button>
                    <Button
                      aria-label={"Добавить в " + c.title}
                      onClick={() => add(c.id)}
                    >
                      <Plus />
                    </Button>
                  </div>
                </div>
                {!hidden &&
                  items.map((row) => {
                    const { task } = row;
                    return (
                      <div key={task.id} className="g-row g-task">
                        <button
                          className="g-name"
                          type="button"
                          onClick={() => open(task.id)}
                          title={task.title}
                        >
                          <span>{task.title}</span>
                          <small>
                            #{task.number}
                            {row.late > 0 && (
                              <b className="g-overdue"> +{row.late} д.</b>
                            )}
                            {task.due
                              ? " · до " + short(task.due)
                              : row.actual
                                ? " · " + row.actual
                                : ""}
                          </small>
                        </button>
                        <Track
                          row={row}
                          first={first}
                          days={days}
                          edit={edit}
                        />
                      </div>
                    );
                  })}
              </section>
            );
          })}
          {!groups.some((g) => g.items.length > 0) && (
            <p className="p-4 text-muted">
              {only ? "Нет задач с датами" : "Нет задач для отображения"}
            </p>
          )}
        </div>
      </div>
      {plan && (
        <Schedule plan={plan} close={() => edit(undefined)} saved={focus} />
      )}
    </section>
  );
}
