import { CardBadges, type Updates } from "../features/board-activity";
import { taskNumber, useOpenSearch } from "../features/search";
import { ensureBacklog } from "../features/backlog";
import { byPriority, priorityProps } from "../features/priority";
import { BoardLanes } from "../features/card-gestures";
import { ColumnSwitcher } from "../features/column-switcher";
import { Gantt } from "./gantt";
import { ListView } from "./list-view";
import {
  List,
  Columns3,
  ChartGantt,
  Archive,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { CardLabels } from "../features/labels";
import { Meta } from "../features/properties";
import { useRef, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { CheckCircle2, Plus } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Loading, Button, Field, Dialog, Menu, Problem } from "../shared/ui";
import { Link, useSearchParams } from "react-router-dom";
import { TaskPanel, NewTaskPanel } from "./task-panel";
import { AlignLeft, Layers } from "lucide-react";
import {
  Lane,
  DragBoard,
  DraggableCard,
  BacklogTarget,
} from "../features/drag";
type Column = Model["Column"];
const palette = [
  "#5883a5",
  "#3677c1",
  "#b6742c",
  "#935ec0",
  "#298365",
  "#c55350",
];
export function Kanban({ bid, updates }: { bid: string; updates?: Updates }) {
  const params = { path: { bid } };
  const key = ["board", bid];
  const refresh = async () => {
    await cache.invalidateQueries({ queryKey: key });
  };
  const {
    data: columns = [],
    error,
    isPending,
  } = useQuery({
    queryKey: [...key, "columns"],
    queryFn: async () =>
      (await api.GET("/api/v1/boards/{bid}/columns", { params })).data ?? [],
  });
  const cols = columns.filter((c) => !c.backlog);
  const backlog = columns.find((c) => c.backlog);
  const [editing, edit] = useState<Column | "new" | null>(null);
  const change = useMutation({
    mutationFn: async (action: () => Promise<unknown>) => {
      await action();
      await refresh();
      edit(null);
    },
  });
  const order = (ids: string[]) =>
    change.mutate(() =>
      api.PUT("/api/v1/boards/{bid}/order", { params, body: ids }),
    );
  function shift(i: number, j: number) {
    const ids = cols.map((c) => c.id);
    ids.splice(j, 0, ...ids.splice(i, 1));
    order(ids);
  }
  const column = editing === "new" ? null : editing;
  const [search, setSearch] = useSearchParams();
  const tid = search.get("task");
  const [adding, add] = useState("");
  const cards = useQuery({
    queryKey: [...key, "tasks"],
    select: byPriority,
    queryFn: async () =>
      (await api.GET("/api/v1/boards/{bid}/tasks", { params })).data ?? [],
  });
  const all = cards.data ?? [];
  const list = search.get("view") === "list";
  const gantt = search.get("view") === "gantt";
  const planning = search.get("view") === "backlog";
  const [idea, setIdea] = useState("");
  const capture = useMutation({
    mutationFn: async (title: string) => {
      const cid = backlog?.id ?? (await ensureBacklog(bid));
      const { data } = await api.POST("/api/v1/boards/{bid}/tasks", {
        params,
        body: { title, cid, description: "" },
      });
      if (data) filter("task", data);
    },
    onSuccess: () => setIdea(""),
    onSettled: refresh,
  });
  const inBacklog = (t: Model["Task"]) =>
    t.placements.some((p) => p.board_id === bid && p.column_id === backlog?.id);
  const scoped = all.filter((t) => inBacklog(t) === planning);

  const q = search.get("q") ?? "";
  const priority = search.get("priority") ?? "";
  const tag = search.get("tag") ?? "";
  const [panel, setPanel] = useState<"search" | "filters" | null>(null);
  const searchInput = useRef<HTMLInputElement>(null);
  const filterCount = Number(!!priority) + Number(!!tag);
  const tags = Array.from(new Set(scoped.flatMap((t) => t.labels)));
  function filter(key: string, v: string) {
    const next = new URLSearchParams(window.location.search);
    if (key === "task") next.delete("comment");
    if (v) next.set(key, v);
    else next.delete(key);
    setSearch(next, { replace: true });
  }
  const number = taskNumber(q);
  const openSearch = useOpenSearch();
  const visible = scoped.filter(
    (t) =>
      (!priority || priority === t.priority) &&
      (!tag || t.labels.includes(tag)) &&
      (number !== undefined
        ? String(t.number) === number
        : (t.title + " " + t.description)
            .toLowerCase()
            .includes(q.toLowerCase())),
  );
  const tasks = (cid: string) =>
    visible.filter((t) =>
      t.placements.some((p) => p.board_id === bid && p.column_id === cid),
    );
  const destination = cols.find((c) => c.id === adding);
  if (isPending || cards.isPending)
    return <Loading kind="board" label="Загружаем доску" />;
  return (
    <DragBoard bid={bid} cols={columns} all={all}>
      <Problem error={error ?? change.error} />
      <Problem error={cards.error} />
      <div
        className="toolbar"
        data-tour-ready="true"
        data-panel={panel}
        onKeyDown={(e) => {
          if (e.key === "Escape") setPanel(null);
        }}
      >
        <div className="toggle">
          <Button
            data-tour="kanban"
            aria-pressed={!list && !planning && !gantt}
            onClick={() => filter("view", "")}
          >
            <Columns3 />
            Доска
          </Button>
          <Button
            data-tour="list"
            aria-pressed={list}
            onClick={() => filter("view", "list")}
          >
            <List />
            Список
          </Button>
          <Button aria-pressed={gantt} onClick={() => filter("view", "gantt")}>
            <ChartGantt />
            Гант
          </Button>
          <BacklogTarget
            selected={planning}
            open={() => filter("view", "backlog")}
          />
        </div>
        <Button
          className="board-tool"
          aria-label="Поиск задач на текущей доске"
          aria-expanded={panel === "search"}
          data-active={!!q}
          onClick={() => {
            if (panel === "search") setPanel(null);
            else {
              setPanel("search");
              requestAnimationFrame(() => searchInput.current?.focus());
            }
          }}
        >
          <Search />
          {q && <span className="search-dot" />}
        </Button>
        <Button
          className="board-tool"
          aria-label={"Фильтры доски, активно " + filterCount}
          aria-expanded={panel === "filters"}
          data-active={filterCount > 0}
          onClick={() => setPanel(panel === "filters" ? null : "filters")}
        >
          <SlidersHorizontal />
          {filterCount > 0 && <span>{filterCount}</span>}
        </Button>
        <input
          ref={searchInput}
          aria-label="Поиск на доске"
          type="search"
          value={q}
          placeholder="Поиск на доске"
          title="Введите номер и нажмите Enter для поиска по всем доскам"
          onKeyDown={(e) => {
            if (e.key === "Enter" && number !== undefined) {
              e.preventDefault();
              openSearch(q);
            }
          }}
          onChange={(e) => filter("q", e.target.value)}
        />
        <select
          aria-label="Приоритет"
          value={priority}
          onChange={(e) => filter("priority", e.target.value)}
        >
          <option value="">Любой приоритет</option>
          <option value="high">Высокий</option>
          <option value="normal">Обычный</option>
          <option value="low">Низкий</option>
        </select>
        {(tags.length > 0 || tag) && (
          <select
            aria-label="Метка"
            value={tag}
            onChange={(e) => filter("tag", e.target.value)}
          >
            <option value="">Все метки</option>
            {tags.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        )}
        {(q || priority || tag) && (
          <Button
            className="reset-board"
            onClick={() =>
              setSearch(
                planning ? { view: "backlog" } : list ? { view: "list" } : {},
              )
            }
          >
            Сбросить ({visible.length})
          </Button>
        )}
      </div>
      {planning && (
        <>
          <form
            className="row backlog-form"
            onSubmit={(e) => {
              e.preventDefault();
              if (idea.trim() && !capture.isPending)
                capture.mutate(idea.trim());
            }}
          >
            <input
              aria-label="Новая идея или задача"
              placeholder="Записать идею или задачу…"
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              readOnly={capture.isPending}
              required
              maxLength={250}
            />
            <Button
              type="submit"
              className="primary"
              aria-label="Добавить в бэклог"
              disabled={!idea.trim() || capture.isPending}
            >
              <Plus />
              Добавить
            </Button>
          </form>
          <Problem error={capture.error} />
        </>
      )}
      {gantt ? (
        <Gantt
          columns={cols}
          tasks={tasks}
          open={(id) => filter("task", id)}
          add={add}
        />
      ) : planning && !visible.length ? (
        <div className="empty">
          {scoped.length ? (
            "Нет задач по выбранным фильтрам"
          ) : (
            <>
              <Archive />
              <h2>Бэклог пуст</h2>
              <p>
                Запишите идею выше или выберите «Бэклог» в расположении задачи.
              </p>
            </>
          )}
        </div>
      ) : planning || (list && cols.length) ? (
        <ListView
          bid={bid}
          cols={columns}
          planning={planning}
          search={search}
          tasks={tasks}
          updates={updates}
        />
      ) : (
        <BoardLanes>
          {cols.map((c, i) => (
            <Lane key={c.id} id={c.id}>
              <div data-tour="stage" className="row lanehead">
                <ColumnSwitcher
                  columns={cols}
                  index={i}
                  count={tasks(c.id).length}
                  create={() => edit("new")}
                />
                <div className="row lane-title">
                  {c.completed ? (
                    <CheckCircle2 color={c.color} />
                  ) : (
                    <span
                      className="statusdot"
                      style={{ borderColor: c.color }}
                    />
                  )}
                  <h2 className="grow">{c.title}</h2>
                  <small>{tasks(c.id).length}</small>
                </div>
                <Button
                  data-tour="add"
                  aria-label={"Добавить в " + c.title}
                  onClick={() => add(c.id)}
                >
                  <Plus />
                </Button>
                <Menu
                  title={"Колонка " + c.title}
                  items={{
                    Изменить: () => edit(c),
                    ...(i > 0
                      ? { "Сдвинуть влево": () => shift(i, i - 1) }
                      : {}),
                    ...(i < cols.length - 1
                      ? { "Сдвинуть вправо": () => shift(i, i + 1) }
                      : {}),
                    Удалить: () => {
                      if (confirm("Удалить пустую колонку?"))
                        change.mutate(() =>
                          api.DELETE("/api/v1/boards/{bid}/columns/{cid}", {
                            params: { path: { bid, cid: c.id } },
                          }),
                        );
                    },
                  }}
                />
              </div>
              <div className="cards">
                {!q && !filterCount && !cards.error && (
                  <div className="empty-lane">
                    <img src="/shark-128.png" width="72" height="72" alt="" />
                    <strong>Здесь пока нет задач</strong>
                  </div>
                )}
                {tasks(c.id).map((t) => (
                  <DraggableCard key={t.id} id={t.id}>
                    <div className="card" {...priorityProps(t.priority)}>
                      <CardLabels task={t} bid={bid} />
                      <Link
                        data-tour="task"
                        className="card-content"
                        to={
                          "?" +
                          new URLSearchParams([
                            ...search,
                            ["task", t.id],
                          ]).toString()
                        }
                      >
                        <CardBadges item={updates?.get(t.id)} />
                        <strong>{t.title}</strong>
                        {t.description && (
                          <p className="line-clamp-2 text-muted">
                            {t.description}
                          </p>
                        )}
                        <div className="row flex-wrap">
                          <small>#{t.number}</small>
                          {t.priority === "high" && (
                            <span className="urgent">Высокий</span>
                          )}
                          <Meta task={t} />
                          {t.description && <AlignLeft />}
                          {t.placements.length > 1 && (
                            <span className="row ml-auto">
                              <Layers />
                              {t.placements.length}
                            </span>
                          )}
                        </div>
                      </Link>
                    </div>
                  </DraggableCard>
                ))}
                <Button className="newtask" onClick={() => add(c.id)}>
                  <Plus />
                  Добавить задачу
                </Button>
              </div>
            </Lane>
          ))}
          <Button
            data-tour="column"
            className="addlane"
            onClick={() => edit("new")}
          >
            <Plus />
            Добавить колонку
          </Button>
        </BoardLanes>
      )}
      {destination && (
        <NewTaskPanel bid={bid} column={destination} close={() => add("")} />
      )}
      {tid && (
        <TaskPanel
          tid={tid}
          board={{ bid, columns, through: updates?.get(tid)?.latest_activity }}
          close={() => filter("task", "")}
        />
      )}
      {editing && (
        <Dialog
          title={column ? "Изменить колонку" : "Новая колонка"}
          close={() => {
            edit(null);
            change.reset();
          }}
        >
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              change.mutate(() =>
                api.PUT("/api/v1/boards/{bid}/columns", {
                  params,
                  body: {
                    title: String(f.get("title")),
                    cid: column?.id ?? null,
                    color: String(f.get("color")),
                    completed: f.has("done"),
                  },
                }),
              );
            }}
          >
            <Field
              label="Название колонки"
              name="title"
              required
              maxLength={80}
              defaultValue={column?.title}
            />
            <div className="row">
              {palette.map((color, i) => (
                <input
                  key={color}
                  type="radio"
                  name="color"
                  aria-label={"Оттенок " + (i + 1)}
                  value={color}
                  defaultChecked={
                    color ===
                    (column?.color ?? palette[cols.length % palette.length])
                  }
                  style={{ accentColor: color, borderColor: color }}
                />
              ))}
            </div>
            <label className="row">
              <input
                type="checkbox"
                name="done"
                defaultChecked={column?.completed}
              />
              Задачи здесь завершены
            </label>
            <Problem error={change.error} />
            <Button
              className="primary"
              type="submit"
              disabled={change.isPending}
            >
              Сохранить
            </Button>
          </form>
        </Dialog>
      )}
    </DragBoard>
  );
}
