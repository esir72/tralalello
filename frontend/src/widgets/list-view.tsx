import { CardBadges, type Updates } from "../features/board-activity";
import { ensureBacklog } from "../features/backlog";
import { priorityProps } from "../features/priority";
import { Link } from "react-router-dom";
import { api, cache, type Model } from "../shared/api";
import { useMutation } from "@tanstack/react-query";
import { Labels } from "../features/labels";
import { Meta } from "../features/properties";
import { Problem } from "../shared/ui";
type Task = Model["Task"];
export function ListView({
  updates,
  cols,
  planning,
  bid,
  tasks,
  search,
}: {
  updates?: Updates;
  planning: boolean;
  cols: Model["Column"][];
  bid: string;
  tasks: (id: string) => Task[];
  search: URLSearchParams;
}) {
  const move = useMutation({
    mutationFn: async ({ task, cid }: { task: Task; cid: string }) => {
      const version = task.placements.find((p) => p.board_id === bid)!.version;
      await api.PATCH("/api/v1/tasks/{tid}/placements/{bid}", {
        params: { path: { tid: task.id, bid } },
        body: {
          cid: cid === "backlog" ? await ensureBacklog(bid) : cid,
          version,
        },
      });
    },
    onSettled: () => cache.invalidateQueries({ queryKey: ["board", bid] }),
  });
  return (
    <div className="listview">
      <Problem error={move.error} />
      {cols
        .filter((c) => c.backlog === planning)
        .map((c) => (
          <details open key={c.id}>
            <summary>
              <span
                className="statusdot"
                style={{ borderColor: c.color, display: "inline-block" }}
              />{" "}
              {c.title} · {tasks(c.id).length}
            </summary>
            {tasks(c.id).map((t) => (
              <div
                className="listrow"
                {...priorityProps(t.priority)}
                key={t.id}
              >
                <Link
                  to={
                    "?" +
                    new URLSearchParams([...search, ["task", t.id]]).toString()
                  }
                  className="row"
                >
                  <small>#{t.number}</small>
                  {t.title}
                </Link>
                <div className="row flex-wrap">
                  <CardBadges item={updates?.get(t.id)} />
                  <Labels task={t} />
                  <Meta task={t} />
                </div>
                <select
                  aria-label={"Колонка для " + t.title}
                  value={c.id}
                  disabled={move.isPending}
                  onChange={(e) =>
                    move.mutate({ task: t, cid: e.target.value })
                  }
                >
                  {cols.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.title}
                    </option>
                  ))}
                  {!cols.some((x) => x.backlog) && (
                    <option value="backlog">Бэклог</option>
                  )}
                </select>
              </div>
            ))}
          </details>
        ))}
    </div>
  );
}
