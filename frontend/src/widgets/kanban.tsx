import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { CheckCircle2, Plus } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Button, Field, Dialog, Menu, Problem } from "../shared/ui";
// imports
type Column = Model["Column"];
const palette = [
  "#748377",
  "#3677c1",
  "#b6742c",
  "#935ec0",
  "#298365",
  "#c55350",
];
export function Kanban({ bid }: { bid: string }) {
  const params = { path: { bid } };
  const key = ["board", bid];
  const refresh = async () => {
    await cache.invalidateQueries({ queryKey: key });
  };
  const {
    data: cols = [],
    error,
    isLoading,
  } = useQuery({
    queryKey: [...key, "columns"],
    queryFn: async () =>
      (await api.GET("/api/v1/boards/{bid}/columns", { params })).data ?? [],
  });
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
  // hooks
  if (isLoading) return <p>Загрузка…</p>;
  return (
    <>
      <Problem error={error ?? change.error} />
      {/* top */}
      <div className="lanes">
        {cols.map((c, i) => (
          <section key={c.id} className="lane">
            <div className="row lanehead">
              {c.completed ? (
                <CheckCircle2 color={c.color} />
              ) : (
                <span className="statusdot" style={{ borderColor: c.color }} />
              )}
              <h2 className="grow">{c.title}</h2>
              {/* count */}
              <Menu
                title={"Колонка " + c.title}
                items={{
                  Изменить: () => edit(c),
                  ...(i > 0 ? { "Сдвинуть влево": () => shift(i, i - 1) } : {}),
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
            {/* tasks */}
          </section>
        ))}
        <Button className="addlane" onClick={() => edit("new")}>
          <Plus />
          Добавить колонку
        </Button>
      </div>
      {/* details */}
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
    </>
  );
}
