import type { Model } from "../shared/api";
export type Task = Model["Task"];
export type Plan = {
  task: Task;
  actual?: string;
  start?: string;
  end?: string;
};
export const day = 86400000;
export const index = (iso: string) => Date.parse(iso) / day;
export const iso = (n: number) => new Date(n * day).toISOString().slice(0, 10);
const date = new Intl.DateTimeFormat("ru", {
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});
export const week = new Intl.DateTimeFormat("ru", {
  weekday: "short",
  timeZone: "UTC",
});
export const period = new Intl.DateTimeFormat("ru", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
export const short = (s: string) => date.format(index(s) * day);

export function localDay(value: Date) {
  return Date.UTC(value.getFullYear(), value.getMonth(), value.getDate()) / day;
}

export function timeline(task: Task, column: Model["Column"], today: number) {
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
    column,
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

export type Row = ReturnType<typeof timeline>;
export type GroupBy = "stage" | "assignee" | "label" | "none";
export const scales = {
  days: { pixels: 48, horizon: 84, step: 7 },
  weeks: { pixels: 15, horizon: 210, step: 28 },
  months: { pixels: 5, horizon: 540, step: 91 },
};
export type Scale = keyof typeof scales;

const month = new Intl.DateTimeFormat("ru", {
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const brief = new Intl.DateTimeFormat("ru", {
  month: "short",
  timeZone: "UTC",
});

// Widths use calendar days even when the header displays weeks or variable-length months.
export function calendar(first: number, days: number, scale: Scale) {
  type Cell = {
    n: number;
    count: number;
    text: string;
    weekday?: string;
    weekend?: boolean;
  };
  const cells: Cell[] = [];
  const bands: Cell[] = [];
  for (let n = first; n < first + days; n++) {
    const d = new Date(n * day);
    const monday = d.getUTCDay() === 1;
    const newMonth = d.getUTCDate() === 1;
    const band =
      scale === "months" ? String(d.getUTCFullYear()) : month.format(d);
    if (!bands.length || band !== bands.at(-1)?.text)
      bands.push({ n, count: 1, text: band });
    else bands[bands.length - 1]!.count++;
    if (
      !cells.length ||
      scale === "days" ||
      (scale === "weeks" ? monday : newMonth)
    ) {
      cells.push({
        n,
        count: 1,
        text:
          scale === "months"
            ? brief.format(d)
            : scale === "weeks"
              ? short(iso(n))
              : String(d.getUTCDate()),
        weekday: scale === "days" ? week.format(d) : undefined,
        weekend: scale === "days" && [0, 6].includes(d.getUTCDay()),
      });
    } else cells[cells.length - 1]!.count++;
  }
  return { cells, bands };
}

export function groupRows(
  rows: Row[],
  columns: Model["Column"][],
  by: GroupBy,
) {
  type Group = { id: string; title: string; color: string; items: Row[] };
  const groups = new Map<string, Group>();
  function group(id: string, title: string, color = "#518bc4") {
    const old = groups.get(id);
    if (old) return old;
    const item: Group = { id, title, color, items: [] };
    groups.set(id, item);
    return item;
  }
  if (by === "stage") for (const c of columns) group(c.id, c.title, c.color);
  for (const row of rows) {
    const { task, column } = row;
    if (by === "stage") group(column.id, column.title).items.push(row);
    else if (by === "assignee")
      group(
        task.assignee ?? "",
        task.assigned_name ?? "Без исполнителя",
      ).items.push(row);
    else if (by === "label") {
      for (const name of task.labels.length ? task.labels : [""])
        group(name, name || "Без метки", task.label_colors[name]).items.push(
          row,
        );
    } else group("all", "Все задачи").items.push(row);
  }
  return [...groups.values()];
}

export type Mode = "move" | "left" | "right" | "create";
export function shift(row: Row, mode: Mode, from: number, to: number) {
  const start = row.planned ?? row.due ?? from;
  const end = row.due ?? from;
  switch (mode) {
    case "move":
      return {
        start: row.planned === null ? null : start + to - from,
        due: end + to - from,
      };
    case "left":
      return { start: Math.min(to, end), due: end };
    case "right":
      return { start, due: Math.max(start, to) };
    case "create":
      return { start: Math.min(from, to), due: Math.max(from, to) };
  }
}
