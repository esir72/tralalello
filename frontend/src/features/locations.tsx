import { ensureBacklog } from "./backlog";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Minus, Plus } from "lucide-react";
import { api, cache, type Model } from "../shared/api";
import { Loading, Button, Problem } from "../shared/ui";

export function Locations({
  task,
  close,
}: {
  task: Model["Task"];
  close: () => void;
}) {
  const { data: boards = [] } = useQuery({
    queryKey: ["boards"],
    queryFn: async () => (await api.GET("/api/v1/boards")).data ?? [],
  });
  const [target, pick] = useState("");
  const more = boards.filter(
    (b) => !task.placements.some((p) => p.board_id === b.id),
  );
  return (
    <div className="stack">
      <h2>Расположение</h2>
      {task.placements.map((p) => (
        <LocationRow
          key={p.id}
          name={boards.find((b) => b.id === p.board_id)?.title ?? "Доска"}
          bid={p.board_id}
          placement={p}
          tid={task.id}
          close={close}
        />
      ))}
      {more.length > 0 && (
        <>
          <select
            aria-label="Добавить на доску"
            value={target}
            onChange={(e) => pick(e.target.value)}
          >
            <option value="">Добавить на доску…</option>
            {more.map((b) => (
              <option key={b.id} value={b.id}>
                {b.title}
              </option>
            ))}
          </select>
          {target && more.some((b) => b.id === target) && (
            <LocationRow
              key={target}
              name="Выберите колонку"
              tid={task.id}
              bid={target}
              close={() => {
                pick("");
                if (!task.placements.length) close();
              }}
            />
          )}
        </>
      )}
    </div>
  );
}
function LocationRow({
  tid,
  bid,
  placement,
  name,
  close,
}: {
  tid: string;
  bid: string;
  placement?: Model["Placement"];
  name: string;
  close: () => void;
}) {
  const {
    data: columns = [],
    isLoading,
    error,
  } = useQuery({
    queryKey: ["board", bid, "columns"],
    queryFn: async () =>
      (
        await api.GET("/api/v1/boards/{bid}/columns", {
          params: { path: { bid } },
        })
      ).data ?? [],
  });
  const [selected, select] = useState("");
  const action = useMutation({
    mutationFn: async (cid: string) => {
      if (cid === "backlog") cid = await ensureBacklog(bid);
      const params = { path: { tid, bid } };
      const url = "/api/v1/tasks/{tid}/placements/{bid}";
      if (!cid) await api.DELETE(url, { params });
      else if (placement)
        await api.PATCH(url, {
          params,
          body: { cid, version: placement.version },
        });
      else await api.POST(url, { params, body: { cid } });
      if (!cid || !placement) close();
    },
    onSettled: () => cache.invalidateQueries(),
  });
  return (
    <div>
      <div className="row">
        <label className="flex-1">
          {name}
          {columns.length ? (
            <select
              disabled={action.isPending}
              value={placement?.column_id ?? (selected || columns[0]!.id)}
              onChange={(e) =>
                placement
                  ? action.mutate(e.target.value)
                  : select(e.target.value)
              }
            >
              {columns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
              {!columns.some((c) => c.backlog) && (
                <option value="backlog">Бэклог</option>
              )}
            </select>
          ) : (
            <small>
              {isLoading ? (
                <Loading label="Загружаем колонки" />
              ) : (
                "Сначала создайте колонку на этой доске"
              )}
            </small>
          )}
        </label>
        {placement ? (
          <Button
            className="self-end"
            aria-label="Убрать с доски"
            onClick={() => {
              if (confirm("Убрать задачу только с этой доски?"))
                action.mutate("");
            }}
          >
            <Minus />
          </Button>
        ) : (
          <Button
            disabled={!columns.length || action.isPending}
            className="primary self-end"
            onClick={() => action.mutate(selected || columns[0]!.id)}
          >
            <Plus />
            Добавить
          </Button>
        )}
      </div>
      <Problem error={error ?? action.error} />
    </div>
  );
}
