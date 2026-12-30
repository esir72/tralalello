import { useRef, useState, useLayoutEffect, useEffect, useMemo } from "react";
import { useMutation } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Plus, ChevronDown } from "lucide-react";
import { Dates } from "../features/properties";
import { api, cache, type Model } from "../shared/api";
import { Button, Dialog, Problem } from "../shared/ui";
import "./gantt.css";

import {
  type Plan,
  type Task,
  day,
  index,
  iso,
  short,
  localDay,
  period,
  timeline,
  groupRows,
  scales,
  calendar,
  type Row,
  type Scale,
  type GroupBy,
} from "./gantt-model";
import { Track, type Change } from "./gantt-track";
import {
  ChevronsDownUp,
  ChevronsUpDown,
  Undo2,
  X,
  CalendarRange,
} from "lucide-react";

async function setDates(task: Task, start: string | null, due: string | null) {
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
        start_date: start,
        due,
      },
    },
  });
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
      await setDates(task, String(form.get("start_date") || "") || null, due);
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

function Axis({
  first,
  days,
  px,
  scale,
  today,
  children,
}: {
  children: React.ReactNode;
  first: number;
  days: number;
  px: number;
  scale: Scale;
  today: number;
}) {
  const { cells, bands } = useMemo(
    () => calendar(first, days, scale),
    [first, days, scale],
  );
  return (
    <>
      <div className="g-grid" aria-hidden>
        {cells.map((c) => (
          <i
            key={c.n}
            data-weekend={c.weekend}
            style={{ width: c.count * px }}
          />
        ))}
        <div className="g-today" style={{ left: (today - first + 0.5) * px }} />
      </div>
      <div className="g-row g-header">
        <strong>Задача{children}</strong>
        <div>
          <div className="g-bands">
            {bands.map((b) => (
              <div key={b.n} style={{ width: b.count * px }}>
                <strong>{b.text}</strong>
              </div>
            ))}
          </div>
          <div className="g-ticks">
            {cells.map((c) => (
              <span
                style={{ width: c.count * px }}
                key={c.n}
                data-today={today >= c.n && today < c.n + c.count}
                data-weekend={c.weekend}
                title={period.format(c.n * day)}
              >
                {c.weekday} <b>{c.text}</b>
              </span>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}

function Summary({
  items,
  first,
  px,
}: {
  items: Row[];
  first: number;
  px: number;
}) {
  let min = Infinity,
    max = -Infinity;
  for (const r of items) {
    if (r.due === null) continue;
    min = Math.min(min, r.planned ?? r.due);
    max = Math.max(max, r.due);
  }
  if (!Number.isFinite(min)) return null;
  return (
    <div
      className="g-summary"
      title={short(iso(min)) + " — " + short(iso(max))}
    >
      <i style={{ left: (min - first) * px, width: (max - min + 1) * px }} />
    </div>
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
  const [scale, zoom] = useState<Scale>("days");
  const [by, group] = useState<GroupBy>("stage");
  const [mode, filter] = useState("all");
  const [order, sort] = useState("date");
  const [anchor, setAnchor] = useState(today);
  const [plan, edit] = useState<Plan>();
  const [closed, fold] = useState<string[]>([]);
  const [undo, setUndo] = useState<Change>();
  const scroll = useRef<HTMLDivElement>(null);
  const { pixels: px, horizon, step } = scales[scale];
  const first = anchor - horizon;
  const days = horizon * 2;
  const rows = columns.flatMap((c) =>
    tasks(c.id).map((t) => timeline(t, c, today)),
  );
  const noPlan = rows.filter((r) => !r.task.due).length;
  const visible = rows.filter(
    (r) =>
      mode === "all" ||
      (mode === "unscheduled" ? !r.task.due : r.sort !== Infinity),
  );
  if (order === "date")
    visible.sort((a, b) => a.sort - b.sort || a.task.number - b.task.number);
  if (order === "due")
    visible.sort(
      (a, b) =>
        (a.due ?? Infinity) - (b.due ?? Infinity) ||
        a.task.number - b.task.number,
    );
  const groups = groupRows(visible, columns, by);
  const save = useMutation({
    mutationFn: ({ task, start, due }: Change) => setDates(task, start, due),
    onSuccess: (_, change) => {
      const { task } = change;
      setUndo(
        change.undo
          ? undefined
          : {
              task: { ...task, version: task.version + 1 },
              start: task.start_date,
              due: task.due,
              undo: true,
            },
      );
    },
    onSettled: () => cache.invalidateQueries(),
  });
  useEffect(() => {
    if (!undo) return;
    const timer = setTimeout(() => setUndo(undefined), 7000);
    return () => clearTimeout(timer);
  }, [undo]);
  const go = (n: number) => {
    if (Math.abs(n - anchor) > horizon / 2) {
      setAnchor(n);
      return;
    }
    if (scroll.current) scroll.current.scrollLeft = (n - first - 1) * px;
  };
  useLayoutEffect(() => {
    if (scroll.current) scroll.current.scrollLeft = (horizon - 1) * px;
  }, [anchor, horizon, px]);
  const jump = (direction: number) => {
    const left = scroll.current?.scrollLeft ?? 0;
    go(first + Math.round(left / px) + 1 + direction * step);
  };
  function changeScale(value: Scale) {
    setAnchor(first + 1 + Math.round((scroll.current?.scrollLeft ?? 0) / px));
    zoom(value);
  }
  const collapsed =
    groups.length > 0 && groups.every((g) => closed.includes(g.id));
  return (
    <section className="gantt" aria-label="Диаграмма Ганта">
      <div className="g-controls">
        <div className="g-nav">
          <Button aria-label="Предыдущий период" onClick={() => jump(-1)}>
            <ChevronLeft />
          </Button>
          <Button className="outlineBtn" onClick={() => go(today)}>
            Сегодня
          </Button>
          <Button aria-label="Следующий период" onClick={() => jump(1)}>
            <ChevronRight />
          </Button>
          <label className="g-picker" title="Перейти к дате">
            <CalendarRange />
            <input
              type="date"
              aria-label="Перейти к дате"
              onClick={(e) => e.currentTarget.showPicker?.()}
              onChange={(e) => {
                if (e.target.value) go(index(e.target.value));
              }}
            />
          </label>
        </div>
        <div className="g-scale">
          {(["days", "weeks", "months"] as const).map((value, i) => (
            <Button
              key={value}
              aria-pressed={scale === value}
              onClick={() => changeScale(value)}
            >
              {["Дни", "Недели", "Месяцы"][i]}
            </Button>
          ))}
        </div>
        <select
          aria-label="Группировка"
          value={by}
          onChange={(e) => {
            group(e.target.value as GroupBy);
            fold([]);
          }}
        >
          <option value="stage">По колонкам</option>
          <option value="assignee">По исполнителям</option>
          <option value="label">По меткам</option>
          <option value="none">Без группировки</option>
        </select>
        <select
          aria-label="Сортировка"
          value={order}
          onChange={(e) => sort(e.target.value)}
        >
          <option value="date">По началу</option>
          <option value="due">По сроку</option>
          <option value="board">Как на доске</option>
        </select>
        <select
          aria-label="Показать задачи"
          value={mode}
          onChange={(e) => {
            filter(e.target.value);
            fold([]);
          }}
        >
          <option value="all">Все задачи · {rows.length}</option>
          <option value="dates">Только с датами</option>
          <option value="unscheduled">Без плана · {noPlan}</option>
        </select>
      </div>
      <div className="g-legend">
        <span>План</span>
        <span>Факт</span>
        <span>Просрочка</span>
        <span>◆ Срок</span>
        <span>✓ Готово</span>
        <small>Тяните полосу для переноса, края — для изменения дат</small>
      </div>
      <div ref={scroll} className="g-scroll">
        <div
          className="g-sheet"
          style={{ width: "calc(var(--names) + " + days * px + "px)" }}
        >
          <Axis first={first} days={days} px={px} scale={scale} today={today}>
            <Button
              className="g-fold"
              aria-label={
                collapsed ? "Развернуть все группы" : "Свернуть все группы"
              }
              onClick={() => fold(collapsed ? [] : groups.map((g) => g.id))}
            >
              {collapsed ? <ChevronsUpDown /> : <ChevronsDownUp />}
            </Button>
          </Axis>

          {groups.map((g) => {
            const hidden = closed.includes(g.id);
            return (
              <section key={g.id}>
                <div className="g-row g-group">
                  <div className="g-group-name">
                    <button
                      type="button"
                      aria-expanded={!hidden}
                      onClick={() =>
                        fold(
                          hidden
                            ? closed.filter((id) => id !== g.id)
                            : [...closed, g.id],
                        )
                      }
                    >
                      {hidden ? <ChevronRight /> : <ChevronDown />}
                      <i style={{ background: g.color }} />
                      <strong>{g.title}</strong>
                      <small>{g.items.length}</small>
                    </button>
                    {by === "stage" && (
                      <Button
                        aria-label={"Добавить в " + g.title}
                        onClick={() => add(g.id)}
                      >
                        <Plus />
                      </Button>
                    )}
                  </div>
                  <Summary items={g.items} first={first} px={px} />
                </div>
                {!hidden &&
                  g.items.map((row) => {
                    const { task, column } = row;
                    return (
                      <div key={task.id} className="g-row g-task">
                        <div className="g-left">
                          <button
                            className="g-name"
                            type="button"
                            onClick={() => open(task.id)}
                            title={task.title}
                          >
                            <span>{task.title}</span>
                            <small>
                              #{task.number}{" "}
                              {row.late > 0 && (
                                <b className="g-overdue"> +{row.late} д.</b>
                              )}{" "}
                              ·{" "}
                              {by === "stage"
                                ? task.assigned_name || "Без исполнителя"
                                : column.title}
                            </small>
                          </button>
                          <button
                            type="button"
                            className="g-jump"
                            aria-label={
                              (row.sort === Infinity
                                ? "Указать сроки"
                                : "Показать на шкале") +
                              " · " +
                              task.title
                            }
                            title={
                              row.sort !== Infinity
                                ? "Показать на шкале"
                                : "Указать сроки"
                            }
                            onClick={() =>
                              row.sort === Infinity
                                ? edit({ task, actual: row.actual })
                                : go(row.due ?? row.sort)
                            }
                          >
                            {task.due ? (
                              short(task.due)
                            ) : row.sort !== Infinity ? (
                              short(iso(row.sort))
                            ) : (
                              <Plus />
                            )}
                          </button>
                        </div>
                        <Track
                          row={row}
                          first={first}
                          px={px}
                          edit={edit}
                          busy={save.isPending}
                          change={save.mutate}
                        />
                      </div>
                    );
                  })}
              </section>
            );
          })}
          {!visible.length && (
            <p className="g-empty">
              {mode === "unscheduled"
                ? "Для всех задач задан срок"
                : "Нет задач для отображения"}
            </p>
          )}
        </div>
      </div>
      {plan && (
        <Schedule plan={plan} close={() => edit(undefined)} saved={go} />
      )}
      {(save.error || undo || save.isPending) && (
        <div className="g-toast" role="status">
          {save.isPending ? (
            "Сохраняем…"
          ) : save.error ? (
            <>
              <Problem error={save.error} />
              <Button
                aria-label="Закрыть"
                onClick={() => {
                  save.reset();
                  setUndo(undefined);
                }}
              >
                <X />
              </Button>
            </>
          ) : (
            undo && (
              <>
                Сроки #{undo.task.number} обновлены
                <Button onClick={() => save.mutate(undo)}>
                  <Undo2 />
                  Отменить
                </Button>
              </>
            )
          )}
        </div>
      )}
    </section>
  );
}
